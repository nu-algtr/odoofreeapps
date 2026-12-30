{
    'name': 'Odoo 18 Asset Management',
    'version': '18.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': (
        'Asset register for Odoo Community: depreciation board, assets from '
        'vendor bills, pause, re-evaluation, sale and disposal, PDF schedule.'
    ),
    'description': """
Odoo 18 Asset Management
========================

Register what the company owns, depreciate it and take it off the books.

Key features
------------
* Linear, degressive, degressive then linear, or no depreciation
* Number of entries, ending date or yearly rate, with prorata temporis
* Assets created from vendor bills, refunds or any journal items
* Pause and resume, change of duration, re-evaluation, sale and disposal
* Entries posted every day, one per asset or grouped by category
* Asset groups, custom properties and standard categories
* Depreciation Schedule in PDF and Assets Analysis

This module is based on "Odoo 18 Assets Management" (om_account_asset) by
Odoo Mates and Odoo SA, published under LGPL-3.
""",
    'author': 'Alligator Infosoft, Odoo Mates, Odoo SA',
    'website': 'https://alligatorinfosoft.com/',
    'maintainer': 'Alligator Infosoft',
    'support': 'sales@alligatorinfosoft.com',
    'license': 'LGPL-3',
    'depends': ['account'],
    'data': [
        'data/account_asset_data.xml',
        'security/account_asset_security.xml',
        'security/ir.model.access.csv',
        'wizard/asset_depreciation_confirmation_wizard_views.xml',
        'wizard/asset_modify_views.xml',
        'wizard/asset_pause_views.xml',
        'wizard/asset_depreciation_schedule_views.xml',
        'wizard/asset_sell_views.xml',
        'wizard/asset_activate_views.xml',
        'wizard/asset_create_from_lines_views.xml',
        'views/account_asset_views.xml',
        'views/asset_group_views.xml',
        'views/account_move_views.xml',
        'views/asset_category_views.xml',
        'views/account_account_views.xml',
        'views/product_views.xml',
        'report/account_asset_report_views.xml',
        'report/report_style.xml',
        'report/report_depreciation_schedule.xml',
    ],
    'images': [
        'static/description/banner.png',
        'static/description/screenshots/form.png',
        'static/description/screenshots/category.png',
        'static/description/screenshots/sell.png',
        'static/description/screenshots/schedule.png',
        'static/description/screenshots/register.png',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
