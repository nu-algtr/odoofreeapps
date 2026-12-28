from odoo import models


class MailActivityPlanTemplate(models.Model):
    _inherit = 'mail.activity.plan.template'

    def _get_date_deadline(self, base_date=False):
        deadline = super()._get_date_deadline(base_date)
        if not self.delay_count:
            return deadline
        company_id = self.env.context.get('workday_company_id')
        company = self.env['res.company'].browse(company_id) or self.company_id or self.env.company
        return company._get_activity_workday(
            deadline,
            backward=self.delay_from == 'before_plan_date',
            user=self._get_workday_user(),
        )

    def _get_workday_user(self):
        """ Person in charge, or nobody when it depends on the document and the
        plan is launched on several of them. """
        on_demand_user = self.env['res.users'].browse(self.env.context.get('workday_on_demand_user_id'))
        if self.responsible_type == 'on_demand':
            return on_demand_user
        if self.responsible_id:
            return self.responsible_id
        model, record_id, user_fname = self.env.context.get('workday_record') or (False, False, False)
        if not record_id:
            return self.env['res.users']
        record = self.env[model].browse(record_id)
        return self._determine_responsible(on_demand_user, user_fname, record)['responsible'] or self.env['res.users']
