from odoo import fields, models
from odoo.fields import Domain
from odoo.tools import format_datetime


class ProductCostAtDate(models.TransientModel):
    _name = 'product.cost.at.date'
    _description = 'Product Cost at Date'

    date = fields.Datetime('Cost at Date', required=True, default=fields.Datetime.now)

    def action_open(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'algtr_product_cost_history.product_cost_history_action')
        action['domain'] = list(
            Domain(self.env.context.get('cost_history_domain') or [])
            & Domain('date', '<=', self.date)
            & (Domain('date_end', '=', False) | Domain('date_end', '>', self.date)))
        action['display_name'] = self.env._("Cost at %s", format_datetime(self.env, self.date, dt_format='short'))
        action['context'] = {}
        return action
