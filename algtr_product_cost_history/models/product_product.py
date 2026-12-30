from odoo import api, fields, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    cost_history_count = fields.Integer(
        'Cost Changes', compute='_compute_cost_history_count', groups='stock.group_stock_manager')

    @api.depends_context('allowed_company_ids')
    def _compute_cost_history_count(self):
        counts = dict(self.env['product.cost.history']._read_group(
            [('product_id', 'in', self.ids)], ['product_id'], ['__count']))
        for product in self:
            product.cost_history_count = counts.get(product._origin, 0)

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        # The first cost of a product is saved by create(), not by write().
        self.env['product.cost.history'].with_context(
            disable_auto_revaluation=True, cost_history_source='opening',
        )._log_changes(
            products, {}, {product.id: product.standard_price for product in products.sudo()})
        return products

    def write(self, vals):
        if 'standard_price' in vals:
            # Before super(): saving a cost can trigger further cost updates.
            self.env['product.cost.history']._log_changes(
                self,
                {product.id: product.standard_price for product in self.sudo()},
                dict.fromkeys(self.ids, vals['standard_price']))
        return super().write(vals)

    def _change_standard_price(self, old_price):
        # Core copies a manual cost to the lots of the product.
        return super(ProductProduct, self.with_context(
            cost_history_source='manual'))._change_standard_price(old_price)

    def action_view_cost_history(self):
        self.ensure_one()
        return self.env['product.cost.history']._get_product_action(self)
