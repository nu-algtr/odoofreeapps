from odoo import models


class MailActivityType(models.Model):
    _inherit = 'mail.activity.type'

    def _get_date_deadline(self):
        """ The company and the user come from the context when the caller knows
        the document: see mail.activity and mail.activity.schedule. """
        deadline = super()._get_date_deadline()
        if not self.delay_count:
            return deadline
        context = self.env.context
        company = self.env['res.company'].browse(context.get('workday_company_id')) or self.env.company
        user = self.env['res.users'].browse(context.get('workday_user_id')) or self.default_user_id
        if not user and not (context.get('workday_role_id') or self.default_role_id):
            user = self.env.user
        return company._get_activity_workday(deadline, user=user)
