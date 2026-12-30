from odoo import api, models


class StockLot(models.Model):
    _inherit = 'stock.lot'

    @api.model_create_multi
    def create(self, vals_list):
        # A new lot starts with the cost of its product.
        lots = super(StockLot, self.with_context(cost_history_source='opening')).create(vals_list)
        return lots.with_env(self.env)

    def write(self, vals):
        if 'standard_price' in vals:
            self.env['product.cost.history']._log_changes(
                self,
                {lot.id: lot.standard_price for lot in self.sudo()},
                dict.fromkeys(self.ids, vals['standard_price']))
        return super().write(vals)
