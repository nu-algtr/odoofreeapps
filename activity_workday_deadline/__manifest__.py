{
    'name': 'Activity Workday Deadline',
    'version': '20.0.1.0.0',
    'category': 'Productivity/Discuss',
    'summary': (
        'Activity deadlines skip weekends, public holidays and, if you want, '
        'the time off of the assigned employee.'
    ),
    'description': """
Activity Workday Deadline for Odoo 20
=====================================

Deadlines calculated by Odoo land on a day when someone is at work.

Key features
------------
* Activity types, suggested next activities, plans and automation rules
* Time off approvals and document requests, when those apps are installed
* Follows the working hours and public holidays of the document's company
* Optional: follow the working hours and time off of the assigned employee
* Flexible working hours, with a choice of weekend
* Plan steps "before" the plan date move back, but never into the past
* Dates chosen by people are kept, and "due today" stays today
* Switch on or off per company
""",
    'author': 'Alligator Infosoft',
    'website': 'https://alligatorinfosoft.com/',
    'maintainer': 'Alligator Infosoft',
    'support': 'sales@alligatorinfosoft.com',
    'license': 'LGPL-3',
    'depends': ['mail', 'resource'],
    'data': [
        'views/mail_activity_schedule_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'images': [
        'static/description/banner.png',
        'static/description/screenshot_wizard.png',
        'static/description/screenshot_settings.png',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
