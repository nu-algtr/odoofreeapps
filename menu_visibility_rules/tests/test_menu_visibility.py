from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestMenuVisibility(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.team = cls.env['res.groups'].create({'name': 'Team'})
        cls.lead = cls.env['res.groups'].create({
            'name': 'Team Lead', 'implied_ids': [Command.link(cls.team.id)]})
        cls.member_user = new_test_user(cls.env, 'mvr_member', groups='base.group_user')
        cls.member_user.groups_id += cls.team
        cls.lead_user = new_test_user(cls.env, 'mvr_lead', groups='base.group_user')
        cls.lead_user.groups_id += cls.lead
        cls.manager = new_test_user(
            cls.env, 'mvr_manager', groups='base.group_user,base.group_erp_manager')
        cls.admin = new_test_user(
            cls.env, 'mvr_admin', groups='base.group_user,base.group_system')

        cls.action = cls.env['ir.actions.act_window'].create({
            'name': 'Partners', 'res_model': 'res.partner'})
        cls.app = cls._menu('App')
        cls.folder = cls._menu('Folder', cls.app)
        cls.entry = cls._menu('Entry', cls.folder, cls.action)
        cls.other = cls._menu('Other', cls.app, cls.action)

    @classmethod
    def _menu(cls, name, parent=None, action=None):
        return cls.env['ir.ui.menu'].create({
            'name': name,
            'parent_id': parent.id if parent else False,
            'action': f'{action._name},{action.id}' if action else False,
        })

    def _rule(self, menus, **vals):
        return self.env['menu.visibility.rule'].create({
            'name': 'Rule', 'menu_ids': [Command.set(menus.ids)], **vals})

    def _loaded(self, user):
        loaded = self.env['ir.ui.menu'].with_user(user).load_menus(False)
        return (self.app | self.folder | self.entry | self.other).filtered(
            lambda menu: menu.id in loaded)

    def test_no_rule_shows_everything(self):
        self.assertEqual(len(self._loaded(self.member_user)), 4)

    def test_hidden_for_one_user(self):
        self._loaded(self.member_user)  # fill the cache
        self.member_user.hidden_menu_ids = self.other
        self.assertNotIn(self.other, self._loaded(self.member_user))
        self.assertIn(self.other, self._loaded(self.lead_user))
        self.assertEqual(self.other.hidden_for_user_ids, self.member_user)
        self.member_user.hidden_menu_ids = False
        self.assertIn(self.other, self._loaded(self.member_user))

    def test_hidden_from_menu_form(self):
        self._loaded(self.member_user)
        self.other.hidden_for_user_ids = self.member_user
        self.assertNotIn(self.other, self._loaded(self.member_user))

    def test_submenus_follow_parent(self):
        self._rule(self.folder, user_ids=self.member_user.ids)
        late = self._menu('Installed later', self.folder, self.action)
        visible = self.env['ir.ui.menu'].with_user(self.member_user)._visible_menu_ids()
        self.assertFalse({self.folder.id, self.entry.id, late.id} & visible)
        self.assertIn(self.other.id, visible)

    def test_empty_folders_disappear(self):
        self._rule(self.entry, user_ids=self.member_user.ids)
        self.assertEqual(self._loaded(self.member_user), self.app | self.other)
        self._rule(self.other, user_ids=self.member_user.ids)
        self.assertFalse(self._loaded(self.member_user))

    def test_group_and_exceptions(self):
        rule = self._rule(self.other, group_ids=self.team.ids)
        self.assertNotIn(self.other, self._loaded(self.member_user))
        self.assertNotIn(self.other, self._loaded(self.lead_user))
        rule.except_group_ids = self.lead
        self.assertNotIn(self.other, self._loaded(self.member_user))
        self.assertIn(self.other, self._loaded(self.lead_user))
        rule.except_user_ids = self.member_user
        self.assertIn(self.other, self._loaded(self.member_user))

    def test_leaving_group(self):
        self._rule(self.other, group_ids=self.team.ids)
        self.assertNotIn(self.other, self._loaded(self.member_user))
        self.member_user.groups_id -= self.team
        self.assertIn(self.other, self._loaded(self.member_user))

    def test_menu_picker_lists_every_menu(self):
        # A menu the manager cannot see must still be available to pick. The views pass this context to the menu fields.
        self.manager.hidden_menu_ids = self.app
        menus = self.env['ir.ui.menu'].with_user(self.manager)
        self.assertNotIn(self.other, menus.search([]))
        self.assertIn(self.other, menus.with_context(
            **{'ir.ui.menu.full_list': True}).search([]))
        for view, field in (('menu.visibility.rule', 'menu_ids'), ('res.users', 'hidden_menu_ids')):
            arch = self.env[view].with_user(self.manager).get_view(
                self.env.ref('base.view_users_form').id if view == 'res.users' else None,
                'form')['arch']
            node = etree.fromstring(arch).find(f".//field[@name='{field}']")
            self.assertIn('ir.ui.menu.full_list', node.get('context'))

    def test_administrator_flag(self):
        self.assertTrue(self.admin.sees_all_menus)
        self.assertFalse(self.manager.sees_all_menus)

    def test_archive_and_delete_rule(self):
        rule = self._rule(self.other, user_ids=self.member_user.ids)
        self.assertNotIn(self.other, self._loaded(self.member_user))
        rule.active = False
        self.assertIn(self.other, self._loaded(self.member_user))
        rule.active = True
        self.assertNotIn(self.other, self._loaded(self.member_user))
        rule.unlink()
        self.assertIn(self.other, self._loaded(self.member_user))

    def test_administrator_sees_everything(self):
        self._rule(self.app, group_ids=self.env.ref('base.group_user').ids)
        self.assertFalse(self._loaded(self.member_user))
        self.assertEqual(len(self._loaded(self.admin)), 4)

    def test_incomplete_rule(self):
        with self.assertRaises(ValidationError):
            self._rule(self.other)
        with self.assertRaises(ValidationError):
            self._rule(self.env['ir.ui.menu'], user_ids=self.member_user.ids)

    def test_copy(self):
        self.member_user.hidden_menu_ids = self.other
        self.lead_user.hidden_menu_ids = self.entry
        wizard = self.env['hidden.menu.copy'].with_user(self.manager).create({
            'source_user_id': self.member_user.id,
            'target_user_ids': self.lead_user.ids,
        })
        wizard.action_copy()
        self.assertEqual(self.lead_user.hidden_menu_ids, self.other | self.entry)
        wizard.mode = 'replace'
        wizard.action_copy()
        self.assertEqual(self.lead_user.hidden_menu_ids, self.other)
        self.member_user.hidden_menu_ids = False
        with self.assertRaises(UserError):
            wizard.action_copy()

    def test_access(self):
        with self.assertRaises(AccessError):
            self.env['menu.visibility.rule'].with_user(self.member_user).search([])
        with self.assertRaises(AccessError):
            self.member_user.with_user(self.member_user).write({'hidden_menu_ids': False})

    def test_manager_forms(self):
        with Form(self.env['menu.visibility.rule'].with_user(self.manager)) as form:
            form.name = 'From the form'
            form.user_ids.add(self.member_user)
            form.menu_ids.add(self.other)
        self.assertNotIn(self.other, self._loaded(self.member_user))
        with Form(self.lead_user.with_user(self.manager), 'base.view_users_form') as form:
            form.hidden_menu_ids.add(self.other)
        self.assertNotIn(self.other, self._loaded(self.lead_user))
