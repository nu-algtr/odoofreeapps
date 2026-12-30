from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    cost_history_count = fields.Integer(
        'Cost Changes', compute='_compute_cost_history_count', groups='stock.group_stock_manager')

    @api.depends_context('allowed_company_ids')
    def _compute_cost_history_count(self):
        counts = dict(self.env['product.cost.history']._read_group(
            [('product_tmpl_id', 'in', self.ids)], ['product_tmpl_id'], ['__count']))
        for template in self:
            template.cost_history_count = counts.get(template._origin, 0)

    def action_view_cost_history(self):
        self.ensure_one()
        return self.env['product.cost.history']._get_product_action(
            self.with_context(active_test=False).product_variant_ids)
