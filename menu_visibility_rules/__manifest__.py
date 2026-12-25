{
    'name': 'Menu Visibility Rules',
    'version': '18.0.1.0.0',
    'category': 'Extra Tools',
    'summary': (
        'Hide menus by user or by group: reusable rules with exceptions, '
        'automatic sub-menus, per-user hidden menus and copy between users.'
    ),
    'description': """
Menu Visibility Rules for Odoo 18
=================================

Give each user a shorter menu.

Key features
------------
* Rules that hide any number of menus from users, groups or both
* Exceptions: keep the menus for chosen users or groups
* Sub-menus follow their parent, including those installed later
* Folders left without any entry disappear
* Hidden Menus tab on the user form for one-off cases
* Copy hidden menus from one user to others, adding or replacing
* Archive a rule to show its menus again
* Administrators always keep the full menu

Hiding a menu does not change access rights: use groups and record rules to
protect data.
""",
    'author': 'Alligator Infosoft',
    'website': 'https://alligatorinfosoft.com/',
    'maintainer': 'Alligator Infosoft',
    'support': 'sales@alligatorinfosoft.com',
    'license': 'OPL-1',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/hidden_menu_copy_views.xml',
        'views/menu_visibility_rule_views.xml',
        'views/res_users_views.xml',
        'views/ir_ui_menu_views.xml',
    ],
    'images': [
        'static/description/banner.png',
        'static/description/icon.png',
        'static/description/screenshots/rule_form.png',
        'static/description/screenshots/rule_list.png',
        'static/description/screenshots/user_hidden_menus.png',
        'static/description/screenshots/copy_hidden_menus.png',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
