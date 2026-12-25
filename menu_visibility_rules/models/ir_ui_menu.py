from odoo import api, fields, models, tools


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    hidden_for_user_ids = fields.Many2many(
        'res.users', 'res_users_hidden_menu_rel', 'menu_id', 'user_id',
        string='Hidden for Users', domain=[('share', '=', False)])
    visibility_rule_ids = fields.Many2many(
        'menu.visibility.rule', 'menu_visibility_rule_menu_rel', 'menu_id', 'rule_id',
        string='Visibility Rules', groups='base.group_erp_manager')

    @api.model
    @tools.ormcache('self.env.uid', 'debug')
    def _visible_menu_ids(self, debug=False):
        # The standard result is cached per set of groups. Ours depends on the
        # user, hence the separate cache.
        visible_ids = super()._visible_menu_ids(debug)
        user = self.env.user
        if user.has_group('base.group_system'):
            return visible_ids
        hidden_menus = (
            user.sudo().hidden_menu_ids
            | self.env['menu.visibility.rule']._get_rules_for_user(user).menu_ids
        )
        if not hidden_menus:
            return visible_ids
        # Without `full_list`, searching menus filters them through this very method.
        all_menus = self.sudo().with_context(
            **{'active_test': False, 'ir.ui.menu.full_list': True})
        hidden_ids = set(all_menus.search([('id', 'child_of', hidden_menus.ids)]).ids)
        return self._drop_empty_folders(visible_ids - hidden_ids)

    @api.model
    def _drop_empty_folders(self, menu_ids):
        """Keep the menus that open something, and the folders leading to them."""
        kept_ids = set()
        for menu in self.sudo().browse(menu_ids):
            if not menu.action:
                continue
            while menu.id in menu_ids and menu.id not in kept_ids:
                kept_ids.add(menu.id)
                menu = menu.parent_id
        return frozenset(kept_ids)
