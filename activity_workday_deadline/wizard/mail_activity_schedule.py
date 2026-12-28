from odoo import api, fields, models


class MailActivitySchedule(models.TransientModel):
    _inherit = 'mail.activity.schedule'

    workday_proposed_deadline = fields.Date(
        help='Last deadline proposed, to tell it from a date chosen by the user.')

    def _with_workday_context(self):
        self.ensure_one()
        res_ids = self._evaluate_res_ids() if self.res_model else []
        return self.with_context(
            workday_company_id=(self.company_id or self.env.company).id,
            workday_user_id=self.activity_user_id.id,
            workday_role_id=self.activity_role_id.id,
            workday_on_demand_user_id=self.plan_on_demand_user_id.id,
            workday_record=(
                (self.res_model, res_ids[0], self.activity_user_id_fname) if len(res_ids) == 1 else False),
        )

    @api.depends('activity_type_id')
    def _compute_date_deadline(self):
        for scheduler in self:
            super(MailActivitySchedule, scheduler._with_workday_context())._compute_date_deadline()
            scheduler.workday_proposed_deadline = scheduler.date_deadline

    @api.onchange('activity_user_id', 'activity_role_id')
    def _onchange_activity_user_id_workday(self):
        """ Someone else may work on other days. A date chosen by hand is kept. """
        if self.activity_type_id and self.date_deadline == self.workday_proposed_deadline:
            self._compute_date_deadline()

    @api.depends('company_id')
    def _compute_plan_schedule_line_ids(self):
        if not self:
            return super()._compute_plan_schedule_line_ids()
        for scheduler in self:
            # The next activities of the preview have their own default user.
            super(MailActivitySchedule, scheduler._with_workday_context().with_context(
                workday_user_id=False, workday_role_id=False))._compute_plan_schedule_line_ids()

    def action_schedule_plan(self):
        return super(MailActivitySchedule, self._with_workday_context()).action_schedule_plan()
