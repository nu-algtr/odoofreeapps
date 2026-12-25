# Activity Workday Deadline

Moves the activity deadlines calculated by Odoo 19 to a working day. Depends on
`mail` and `resource`, so it runs on Community and Enterprise.

## Use

The app is on for every company once installed. In Settings > Activity Workday
Deadline:

* **Working Hours Of**: *Company*, or *Assigned employee* to also skip the days
  off and time off of the person in charge.
* **Weekend for Flexible Hours**: flexible schedules do not say which days are
  worked, so choose the weekend here.
* **Public Holidays**: the holidays that count for the company.

## Behaviour

| Deadline | Moves to |
|---|---|
| Activity type, next activity of a chain | next working day |
| Plan step after the plan date | next working day |
| Plan step before the plan date | previous working day, or the next one if that is already past |
| Automation rule or server action | next working day |
| Document request (Documents) | next working day |
| Time off approval (Time Off) | previous working day, or the next one if that is already past |
| Date chosen by a person, or due today | not moved |

* The delay is counted in calendar days; only the resulting date moves.
* The company is the one of the document, or the current one if it has none.
* If no working day is found within 40 days, the date is not moved. For an
  employee who is away that long, the company hours are used.
* When a plan is launched on several records at once, steps whose responsible
  depends on the record (coach, manager...) follow the company hours.
* Other apps that set a deadline themselves are not affected. To include one,
  extend `mail.activity._get_workday_models()`.

## Tests

    odoo-bin -d <test_db> -i activity_workday_deadline --test-tags /activity_workday_deadline --stop-after-init

Install `hr_holidays` and `documents` too to run the tests of these apps.
