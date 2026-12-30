from odoo import models


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _action_done(self, cancel_backorder=False):
        moves = super(StockMove, self.with_context(
            cost_history_source='move', cost_history_move_ids=self.ids,
        ))._action_done(cancel_backorder=cancel_backorder)
        return moves.with_env(self.env)

    def _set_value(self, correction_quantity=None):
        """Tell the cost history which moves the new cost comes from."""
        return super(StockMove, self.with_context(
            # Outside of _action_done, the value of a finished move is changing.
            cost_history_source=self.env.context.get('cost_history_source') or 'revaluation',
            cost_history_move_ids=self.ids,
        ))._set_value(correction_quantity=correction_quantity)
