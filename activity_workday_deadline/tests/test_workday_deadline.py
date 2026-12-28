from datetime import date, datetime, time

from freezegun import freeze_time

from odoo.tests import Form, TransactionCase, tagged

# January 2027
THU, FRI, SAT, SUN, MON, TUE, WED = (date(2027, 1, day) for day in range(7, 14))
FRIDAY = freeze_time('2027-01-08 09:00:00')


@tagged('post_install', '-at_install')
class TestWorkdayDeadline(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.tz = 'UTC'
        cls.company = cls.env['res.company'].create({'name': 'Workday Main'})
        cls.other_company = cls.env['res.company'].create({'name': 'Workday Other'})
        cls.env.user.company_ids += cls.company + cls.other_company
        cls.env.user.company_id = cls.company
        cls.env = cls.env(context=dict(
            cls.env.context, allowed_company_ids=[cls.company.id, cls.other_company.id]))
        cls.company = cls.company.with_env(cls.env)
        cls.other_company = cls.other_company.with_env(cls.env)
        for company in cls.company + cls.other_company:
            company.tz = 'UTC'
            company.resource_calendar_id = cls._create_calendar(company)
        cls.partner = cls.env['res.partner'].create({'name': 'Customer', 'company_id': cls.company.id})
        cls.other_partner = cls.env['res.partner'].create({
            'name': 'Other customer', 'company_id': cls.other_company.id})
        cls.user = cls.env['res.users'].create({
            'name': 'Worker', 'login': 'workday_worker', 'tz': 'UTC',
            'company_id': cls.company.id, 'company_ids': [(6, 0, cls.company.ids)],
        })

    @classmethod
    def _create_calendar(cls, company, days=range(5), **values):
        return cls.env['resource.calendar'].create({
            'name': 'Hours', 'company_id': company.id,
            'attendance_ids': [(5,)] + [(0, 0, {
                'dayofweek': str(day), 'hour_from': 8, 'hour_to': 12,
            }) for day in days],
            **values,
        })

    def _type(self, days, **values):
        return self.env['mail.activity.type'].create({
            'name': 'Type', 'delay_count': days, 'delay_unit': 'days', **values})

    def _day_off(self, day, company=None, **values):
        company = company or self.company
        leave = self.env['resource.calendar.leaves'].with_company(company).create({
            'name': 'Off',
            'date_from': datetime.combine(day, time.min),
            'date_to': datetime.combine(day, time(23, 59, 59)), **values})
        # Odoo computes the company lazily, from the environment that reads it first
        self.assertEqual(leave.company_id, company)
        return leave

    def _worker_resource(self, calendar):
        self.company.activity_workday_basis = 'employee'
        return self.env['resource.resource'].create({
            'name': 'Worker', 'user_id': self.user.id, 'company_id': self.company.id,
            'calendar_id': calendar.id, 'tz': 'UTC'})

    def _wizard(self, record, **context):
        return Form(self.env['mail.activity.schedule'].with_context(
            active_model=record._name, active_id=record.id, active_ids=record.ids, **context))

    def _server_action(self, days):
        return self.env['ir.actions.server'].create({
            'name': 'Follow up', 'model_id': self.env['ir.model']._get_id('res.partner'),
            'state': 'next_activity', 'activity_type_id': self._type(0).id, 'activity_summary': 'Follow up',
            'activity_date_deadline_range': days, 'activity_date_deadline_range_type': 'days',
            'activity_user_type': 'specific', 'activity_user_id': self.user.id})

    def _run(self, action, records):
        action.with_context(
            active_model=records._name, active_id=records[0].id, active_ids=records.ids).run()

    # ------------------------------------------------------------- activity types

    @FRIDAY
    def test_type_skips_weekend_and_holiday(self):
        self.assertEqual(self._type(1)._get_date_deadline(), MON)
        self.assertEqual(self._type(4)._get_date_deadline(), TUE)
        self._day_off(MON)
        self.assertEqual(self._type(1)._get_date_deadline(), TUE)

    @freeze_time('2027-01-09 09:00:00')
    def test_due_today_stays_today(self):
        self.assertEqual(self._type(0)._get_date_deadline(), SAT)

    @FRIDAY
    def test_switched_off_or_no_working_hours(self):
        self.company.activity_workday_enabled = False
        self.assertEqual(self._type(1)._get_date_deadline(), SAT)
        self.company.activity_workday_enabled = True
        self.company.resource_calendar_id = False
        self.assertEqual(self._type(1)._get_date_deadline(), SAT)

    @FRIDAY
    def test_no_working_day_found(self):
        self._day_off(SAT, date_to=datetime(2027, 6, 1))
        self.assertEqual(self._type(1)._get_date_deadline(), SAT)

    @FRIDAY
    def test_far_time_zones(self):
        """ A morning-only day is still found when it falls outside the UTC day. """
        for tz in ('Pacific/Auckland', 'Pacific/Honolulu'):
            self.company.tz = tz
            self.assertEqual(self._type(3)._get_date_deadline(), MON, tz)
            self.assertEqual(self.company._get_activity_workday(date(2027, 1, 17), backward=True), date(2027, 1, 15), tz)

    @FRIDAY
    def test_training_is_not_a_day_off(self):
        self._day_off(MON, count_as='working_time')
        self.assertEqual(self._type(1)._get_date_deadline(), MON)

    # ------------------------------------------------------------- companies

    @FRIDAY
    def test_holiday_of_other_company_ignored(self):
        """ Even without working hours on the holiday. """
        self._day_off(MON, self.other_company)
        self.assertEqual(self._type(1)._get_date_deadline(), MON)
        self.assertEqual(self._type(1).with_company(self.other_company)._get_date_deadline(), TUE)

    @FRIDAY
    def test_company_of_the_document(self):
        self._day_off(MON, self.other_company)
        activity_type = self._type(1)
        for partner, expected in ((self.partner, MON), (self.other_partner, TUE)):
            wizard = self._wizard(partner)
            wizard.activity_type_id = activity_type
            self.assertEqual(wizard.date_deadline, expected)
        # Odoo refuses to schedule on documents of several companies at once
        for partner in self.partner + self.other_partner:
            self._run(self._server_action(1), partner)
        self.assertEqual(self.partner.activity_ids.date_deadline, MON)
        self.assertEqual(self.other_partner.activity_ids.date_deadline, TUE)

    @FRIDAY
    def test_suggested_next_activity(self):
        self._day_off(MON, self.other_company)
        first = self._type(0, suggested_next_type_id=self._type(1).id)
        for partner, expected in ((self.partner, MON), (self.other_partner, TUE)):
            activity = partner.activity_schedule(activity_type_id=first.id, date_deadline=FRI)
            action = activity.action_feedback_schedule_next()
            wizard = Form(self.env[action['res_model']].with_context(action['context']))
            self.assertEqual(wizard.date_deadline, expected)

    @FRIDAY
    def test_activity_created_without_date(self):
        self._day_off(MON, self.other_company)
        for partner, expected in ((self.partner, MON), (self.other_partner, TUE)):
            activity = self.env['mail.activity'].create({
                'activity_type_id': self._type(1).id, 'res_id': partner.id,
                'res_model_id': self.env['ir.model']._get_id('res.partner')})
            self.assertEqual(activity.date_deadline, expected)

    # ------------------------------------------------------------- dates chosen by people

    @FRIDAY
    def test_chosen_date_kept(self):
        wizard = self._wizard(self.partner)
        wizard.activity_type_id = self._type(1)
        wizard.date_deadline = SUN
        wizard.activity_user_id = self.user
        self.assertEqual(wizard.date_deadline, SUN)
        activity = wizard.save()._action_schedule_activities()
        self.assertEqual(activity.date_deadline, SUN)

    @FRIDAY
    def test_date_from_code_kept(self):
        activity = self.partner.activity_schedule(activity_type_id=self._type(1).id, date_deadline=SUN)
        self.assertEqual(activity.date_deadline, SUN)

    # ------------------------------------------------------------- plans

    def _plan(self, **steps):
        return self.env['mail.activity.plan'].create({
            'name': 'Plan', 'res_model': 'res.partner', 'company_id': False,
            'template_ids': [(0, 0, {
                'activity_type_id': self._type(0).id, 'summary': delay_from, 'delay_count': count,
                'delay_unit': 'days', 'delay_from': delay_from, 'responsible_type': 'on_demand',
            }) for delay_from, count in steps.items()]})

    @freeze_time('2027-01-07 09:00:00')
    def test_plan(self):
        self._day_off(FRI, self.other_company)
        plan = self._plan(before_plan_date=1, after_plan_date=6)
        for partner, before in ((self.partner, FRI), (self.other_partner, THU)):
            wizard = self._wizard(partner, plan_mode=True)
            wizard.plan_id = plan
            wizard.plan_date = SUN
            wizard = wizard.save()
            expected = [before, date(2027, 1, 18)]
            self.assertEqual(sorted(wizard.plan_schedule_line_ids.mapped('line_date_deadline')), expected)
            wizard.action_schedule_plan()
            self.assertEqual(sorted(partner.activity_ids.mapped('date_deadline')), expected)

    @freeze_time('2027-01-10 09:00:00')
    def test_plan_step_not_moved_into_the_past(self):
        step = self._plan(before_plan_date=1).template_ids
        self.assertEqual(step._get_date_deadline(MON), MON)
        # already late in Odoo: still a working day
        self.assertEqual(step._get_date_deadline(SUN), FRI)

    # ------------------------------------------------------------- server actions

    @FRIDAY
    def test_server_action(self):
        self._run(self._server_action(1), self.partner)
        activity = self.partner.activity_ids
        self.assertEqual(activity.date_deadline, MON)
        self.assertFalse(activity.env.context.get('workday_server_action'))

    @FRIDAY
    def test_server_action_plan(self):
        """ The date of the plan is calculated too, so all its steps are moved. """
        action = self._server_action(2)
        action.write({
            'activity_type_id': False, 'activity_plan_id': self._plan(before_plan_date=1, after_plan_date=0).id})
        self._run(action, self.partner)
        due = {activity.summary: activity.date_deadline for activity in self.partner.activity_ids}
        # Sunday: the day before is Saturday, moved back to Friday
        self.assertEqual(due, {'before_plan_date': FRI, 'after_plan_date': MON})

    # ------------------------------------------------------------- flexible hours

    @FRIDAY
    def test_flexible_hours(self):
        self.company.resource_calendar_id = self._create_calendar(self.company, days=(), calendar_type='undefined')
        self.assertEqual(self._type(1)._get_date_deadline(), MON)
        self._day_off(MON)
        self.assertEqual(self._type(1)._get_date_deadline(), TUE)
        self.company.activity_workday_weekend = 'fri_sat'
        self.assertEqual(self._type(1)._get_date_deadline(), SUN)

    @FRIDAY
    def test_flexible_hours_holiday_until_midnight(self):
        self.company.resource_calendar_id = self._create_calendar(self.company, days=(), calendar_type='undefined')
        self._day_off(MON, date_to=datetime.combine(TUE, time.min))
        self.assertEqual(self.company._get_activity_workday(MON), TUE)

    # ------------------------------------------------------------- assigned employee

    @FRIDAY
    def test_employee_hours_and_time_off(self):
        calendar = self._create_calendar(self.company, days=(1, 2, 3))
        resource = self._worker_resource(calendar)
        activity_type = self._type(1, default_user_id=self.user.id)
        self.assertEqual(activity_type._get_date_deadline(), TUE)
        self._day_off(TUE, calendar_id=calendar.id, resource_id=resource.id)
        self.assertEqual(activity_type._get_date_deadline(), WED)
        # nobody else is affected
        self.assertEqual(self._type(1)._get_date_deadline(), MON)
        self.company.activity_workday_basis = 'company'
        self.assertEqual(activity_type._get_date_deadline(), MON)

    @FRIDAY
    def test_employee_away_for_long(self):
        resource = self._worker_resource(self.company.resource_calendar_id)
        self._day_off(SAT, date_to=datetime(2027, 6, 1), resource_id=resource.id)
        self.assertEqual(self._type(1, default_user_id=self.user.id)._get_date_deadline(), MON)

    @FRIDAY
    def test_employee_changed_in_wizard(self):
        self._worker_resource(self._create_calendar(self.company, days=(1, 2, 3)))
        wizard = self._wizard(self.partner)
        wizard.activity_type_id = self._type(1)
        self.assertEqual(wizard.date_deadline, MON)
        wizard.activity_user_id = self.user
        self.assertEqual(wizard.date_deadline, TUE)

    @FRIDAY
    def test_role_follows_company_hours(self):
        """ Nobody is in charge yet: the hours of the current user don't matter. """
        self._worker_resource(self._create_calendar(self.company, days=(1, 2, 3)))
        role = self.env['res.role'].create({'name': 'Support', 'user_ids': [(6, 0, self.user.ids)]})
        activity_type = self._type(1).with_user(self.user).with_context(allowed_company_ids=self.company.ids)
        self.assertEqual(activity_type._get_date_deadline(), TUE)
        self.assertEqual(activity_type.with_context(workday_role_id=role.id)._get_date_deadline(), MON)
        activity_type.sudo().default_role_id = role
        self.assertEqual(activity_type._get_date_deadline(), MON)

    @FRIDAY
    def test_plain_user(self):
        """ No special access is needed to get the deadline. """
        self._worker_resource(self._create_calendar(self.company, days=(1, 2, 3)))
        activity_type = self._type(1).with_user(self.user).with_context(allowed_company_ids=self.company.ids)
        self.assertEqual(activity_type._get_date_deadline(), TUE)

    # ------------------------------------------------------------- other apps

    @FRIDAY
    def test_time_off_approval(self):
        if 'hr.leave' not in self.env:
            self.skipTest('Time Off is not installed')
        approval = self.env.ref('hr_holidays.mail_act_leave_approval')
        approval.write({'delay_count': 1, 'delay_unit': 'days'})
        employee = self.env['hr.employee'].create({
            'name': 'Worker', 'user_id': self.user.id, 'company_id': self.company.id,
            'resource_calendar_id': self.company.resource_calendar_id.id,
            'leave_manager_id': self.env.user.id})
        leave_type = self.env['hr.work.entry.type'].create({
            'name': 'Unpaid', 'code': 'WORKDAY', 'requires_allocation': False, 'leave_validation_type': 'manager',
            'request_unit': 'day', 'unit_of_measure': 'day'})
        # Monday 18: one day before is Sunday 17, so the approval is due on Friday 15
        # asked by the employee: Odoo approves at once the requests made by the approver
        leave = self.env['hr.leave'].with_user(self.user).with_context(
            allowed_company_ids=self.company.ids).create({
            'name': 'Trip', 'employee_id': employee.id, 'work_entry_type_id': leave_type.id,
            'request_date_from': date(2027, 1, 18), 'request_date_to': date(2027, 1, 18)})
        self.assertEqual(set(leave.sudo().activity_ids.mapped('date_deadline')), {date(2027, 1, 15)})

    @FRIDAY
    def test_document_request(self):
        if 'documents.request_wizard' not in self.env:
            self.skipTest('Documents is not installed')
        folder = self.env['documents.document'].create({
            'name': 'Folder', 'type': 'folder', 'company_id': self.company.id})
        document = self.env['documents.request_wizard'].create({
            'name': 'Passport', 'requestee_id': self.user.partner_id.id, 'folder_id': folder.id,
            'activity_type_id': self.env.ref('documents.mail_documents_activity_data_Inbox').id,
            'activity_date_deadline_range': 1, 'activity_date_deadline_range_type': 'days',
        }).request_document()
        self.assertEqual(document.activity_ids.date_deadline, MON)

    # ------------------------------------------------------------- settings

    def test_settings(self):
        settings = self.env['res.config.settings'].create({'activity_workday_basis': 'employee'})
        settings.execute()
        self.assertEqual(self.company.activity_workday_basis, 'employee')
        holiday, other = self._day_off(MON), self._day_off(MON, self.other_company)
        action = settings.action_activity_workday_holidays()
        found = self.env[action['res_model']].search(action['domain'])
        self.assertIn(holiday, found)
        self.assertNotIn(other, found)
