from odoo import models


class IrActionsServer(models.Model):
    _inherit = 'ir.actions.server'

    def _run_action_next_activity_multi(self, eval_context=None):
        # Odoo calculates the deadline inline, so mail.activity adjusts it on creation.
        if self.activity_date_deadline_range > 0:
            self = self.with_context(workday_server_action=True)
        return super(IrActionsServer, self)._run_action_next_activity_multi(eval_context=eval_context)
