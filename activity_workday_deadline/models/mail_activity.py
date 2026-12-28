from odoo import api, fields, models


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    @api.model
    def _get_workday_models(self):
        """ Documents whose app calculates the deadline of its own activities.

        Other apps are left out on purpose: they pass real dates, such as a
        meeting or the end of a certificate.

        :return: {model name: True to move the deadline to an earlier day}
        """
        return {
            'documents.document': False,
            'hr.leave': True,  # approve before the time off starts
        }

    @api.model_create_multi
    def create(self, vals_list):
        from_server_action = self.env.context.get('workday_server_action')
        workday_models = self._get_workday_models()
        today = fields.Date.context_today(self)
        new_vals_list = []
        for vals in vals_list:
            deadline = fields.Date.to_date(vals.get('date_deadline'))
            if deadline and deadline > today:
                model = self._get_workday_model_name(vals)
                calculated = vals.get('automated') and model in workday_models
                # The delay of a plan step is already adjusted by its template.
                step = self.env['mail.activity.plan.template'].browse(vals.get('activity_template_id'))
                if (from_server_action and not step.delay_count) or calculated:
                    company = self._get_workday_company(model, vals.get('res_id'))
                    user = self.env['res.users'].browse(vals.get('user_id'))
                    if not user and not vals.get('role_id'):
                        user = self.env.user
                    backward = not from_server_action and workday_models[model]
                    vals = dict(vals, date_deadline=company._get_activity_workday(
                        deadline, backward=backward, user=user))
            new_vals_list.append(vals)
        if not from_server_action:
            return super().create(new_vals_list)
        # The flag is for these activities only, not for those created in cascade.
        activities = super(MailActivity, self.with_context(workday_server_action=False)).create(new_vals_list)
        return activities.with_env(self.env)

    @api.depends('activity_type_id')
    def _compute_date_deadline(self):
        for activity in self:
            company = activity._get_workday_company(activity.res_model, activity.res_id)
            super(MailActivity, activity.with_context(
                workday_company_id=company.id,
                workday_user_id=activity.user_id.id,
                workday_role_id=activity.role_id.id,
            ))._compute_date_deadline()

    @api.model
    def _get_workday_model_name(self, vals):
        if vals.get('res_model_id'):
            return self.env['ir.model'].sudo().browse(vals['res_model_id']).model
        return vals.get('res_model')

    @api.model
    def _get_workday_company(self, model, record_id):
        """ Company of the document, or the current one if it has none. """
        if not model or not record_id or model not in self.env:
            return self.env.company
        record = self.env[model].sudo().browse(record_id).exists()
        if not record or 'company_id' not in record or record._fields['company_id'].comodel_name != 'res.company':
            return self.env.company
        return self.env['res.company'].browse(record.company_id.id) or self.env.company
