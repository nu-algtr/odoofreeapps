from odoo import Command, fields, models
from odoo.exceptions import UserError


class HiddenMenuCopy(models.TransientModel):
    _name = 'hidden.menu.copy'
    _description = 'Copy Hidden Menus'

    source_user_id = fields.Many2one(
        'res.users', string='From', required=True, domain=[('share', '=', False)])
    target_user_ids = fields.Many2many(
        'res.users', string='To', required=True,
        domain="[('share', '=', False), ('id', '!=', source_user_id)]")
    mode = fields.Selection([
        ('add', 'Add to their hidden menus'),
        ('replace', 'Replace their hidden menus'),
    ], default='add', required=True)

    def action_copy(self):
        self.ensure_one()
        menus = self.source_user_id.hidden_menu_ids
        if not menus:
            raise UserError(self.env._(
                '%s has no hidden menus to copy.', self.source_user_id.name))
        if self.mode == 'replace':
            commands = [Command.set(menus.ids)]
        else:
            commands = [Command.link(menu.id) for menu in menus]
        (self.target_user_ids - self.source_user_id).write({'hidden_menu_ids': commands})
        return {'type': 'ir.actions.act_window_close'}
