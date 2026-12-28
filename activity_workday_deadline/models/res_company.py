from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import fields, models

# How far to look for a working day before giving up.
SEARCH_DAYS = 40

WEEKENDS = {
    'sat_sun': {5, 6},
    'fri_sat': {4, 5},
    'fri': {4},
    'sun': {6},
}


class ResCompany(models.Model):
    _inherit = 'res.company'

    activity_workday_enabled = fields.Boolean('Activity Deadlines on Working Days', default=True)
    activity_workday_basis = fields.Selection(
        [('company', 'Company'), ('employee', 'Assigned employee')],
        string='Working Hours Of', default='company', required=True,
        help='Assigned employee: also skips their time off. The company working '
             'hours are used for people without a working schedule.')
    activity_workday_weekend = fields.Selection(
        [('sat_sun', 'Saturday and Sunday'), ('fri_sat', 'Friday and Saturday'),
         ('fri', 'Friday'), ('sun', 'Sunday')],
        string='Weekend for Flexible Hours', default='sat_sun', required=True,
        help='Flexible working hours do not say which days are worked.')

    def _get_activity_workday(self, deadline, backward=False, user=None):
        """ Return the working day on which an activity should be due.

        :param date deadline: the date calculated by Odoo
        :param bool backward: move to an earlier day instead of a later one. A
            deadline that is not in the past is never moved into the past.
        :param user: the ``res.users`` the activity is assigned to
        :return: ``deadline`` itself if it is a working day, if the company does
            not use the feature or if no working day is found
        """
        self.ensure_one()
        company = self.sudo()
        if not deadline or not company.activity_workday_enabled:
            return deadline
        deadline = fields.Date.to_date(deadline)
        today = fields.Date.context_today(self)
        if backward:
            workday = company._find_workday(deadline, -1, user)
            if workday and (workday >= today or deadline < today):
                return workday
        return company._find_workday(deadline, 1, user) or deadline

    def _find_workday(self, day, step, user=None):
        """ Closest working day from ``day`` included, or None. """
        days = [day + timedelta(days=step * offset) for offset in range(SEARCH_DAYS + 1)]
        for calendar, resource in self._get_activity_schedules(user):
            workdays = self._get_workdays(calendar, resource, min(days), max(days))
            workday = next((d for d in days if d in workdays), None)
            if workday:
                return workday
        return None

    def _get_activity_schedules(self, user=None):
        """ Working hours to try, in order, as (calendar, resource) pairs. """
        self.ensure_one()
        no_resource = self.env['resource.resource']
        schedules = []
        if self.activity_workday_basis == 'employee' and user:
            resource = no_resource.search([
                ('user_id', '=', user.id),
                ('company_id', '=', self.id),
                ('resource_type', '=', 'user'),
            ], limit=1)
            if resource.calendar_id:
                schedules.append((resource.calendar_id, resource))
        if self.resource_calendar_id:
            schedules.append((self.resource_calendar_id, no_resource))
        return schedules

    def _get_workdays(self, calendar, resource, first, last):
        """ Set of the dates between ``first`` and ``last`` with some work time. """
        tz = ZoneInfo(resource.tz or self._get_company_tz())
        start = datetime.combine(first, time.min, tzinfo=tz)
        end = datetime.combine(last, time.max, tzinfo=tz)
        resources_per_tz = {tz: resource}
        # We run as superuser, so holidays of other companies must be left out here.
        domain = [('company_id', 'in', [self.id, False]), ('count_as', '=', 'absence')]
        if not calendar._is_flexible():
            work = calendar._work_intervals_batch(
                start, end, resources_per_tz=resources_per_tz, domain=domain)[resource.id]
            return {interval[0].date() for interval in work}

        days_off = set()
        for leave_start, leave_end, _leave in calendar._leave_intervals_batch(
                start, end, resources_per_tz=resources_per_tz, domain=domain)[resource.id]:
            # A holiday that ends at midnight does not touch the next day.
            last_day = (leave_end - timedelta(microseconds=1)).date()
            length = (last_day - leave_start.date()).days
            days_off.update(leave_start.date() + timedelta(days=i) for i in range(length + 1))
        weekend = WEEKENDS[self.activity_workday_weekend]
        period = (first + timedelta(days=i) for i in range((last - first).days + 1))
        return {day for day in period if day.weekday() not in weekend and day not in days_off}
