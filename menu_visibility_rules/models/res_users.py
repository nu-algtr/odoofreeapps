from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    hidden_menu_ids = fields.Many2many(
        'ir.ui.menu', 'res_users_hidden_menu_rel', 'user_id', 'menu_id',
        string='Hidden Menus', groups='base.group_erp_manager',
        help='Hidden from this user only, together with their sub-menus.')

    @api.model
    def _get_invalidation_fields(self):
        return super()._get_invalidation_fields() | {'hidden_menu_ids'}
