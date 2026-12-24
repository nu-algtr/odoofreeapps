from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MenuVisibilityRule(models.Model):
    _name = 'menu.visibility.rule'
    _description = 'Menu Visibility Rule'
    _order = 'name, id'

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    menu_ids = fields.Many2many(
        'ir.ui.menu', 'menu_visibility_rule_menu_rel', 'rule_id', 'menu_id',
        string='Menus to Hide',
        help='The sub-menus of these menus are hidden too.')
    user_ids = fields.Many2many(
        'res.users', 'menu_visibility_rule_user_rel', 'rule_id', 'user_id',
        string='Users', domain=[('share', '=', False)])
    group_ids = fields.Many2many(
        'res.groups', 'menu_visibility_rule_group_rel', 'rule_id', 'group_id',
        string='Groups',
        help='Applies to every member, including users who get the group '
             'through another one. Use the exceptions to leave some out.')
    except_user_ids = fields.Many2many(
        'res.users', 'menu_visibility_rule_except_user_rel', 'rule_id', 'user_id',
        string='Except Users', domain=[('share', '=', False)])
    except_group_ids = fields.Many2many(
        'res.groups', 'menu_visibility_rule_except_group_rel', 'rule_id', 'group_id',
        string='Except Groups')
    note = fields.Text(string='Notes')

    @api.constrains('menu_ids', 'user_ids', 'group_ids')
    def _check_rule_is_complete(self):
        for rule in self:
            if not rule.menu_ids:
                raise ValidationError(self.env._(
                    'Select at least one menu to hide in the rule "%s".', rule.name))
            if not rule.user_ids and not rule.group_ids:
                raise ValidationError(self.env._(
                    'Select at least one user or group in the rule "%s".', rule.name))

    @api.model
    def _get_rules_for_user(self, user):
        """Return the active rules that apply to ``user``, exceptions included."""
        group_ids = user._get_group_ids()
        return self.sudo().search([
            '|', ('user_ids', 'in', user.ids), ('group_ids', 'in', group_ids),
            ('except_user_ids', 'not in', user.ids),
            ('except_group_ids', 'not in', group_ids),
        ])

    @api.model_create_multi
    def create(self, vals_list):
        rules = super().create(vals_list)
        self.env.registry.clear_cache()
        return rules

    def write(self, vals):
        res = super().write(vals)
        self.env.registry.clear_cache()
        return res

    def unlink(self):
        res = super().unlink()
        self.env.registry.clear_cache()
        return res
