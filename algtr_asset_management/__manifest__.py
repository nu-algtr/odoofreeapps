{
    'name': 'Odoo 20 Asset Management',
    'version': '20.0.2.0.0',
    'category': 'Accounting/Accounting',
    'summary': (
        'Asset register for Odoo Community: depreciation board, assets from '
        'vendor bills, pause, re-evaluation, sale and disposal, PDF schedule.'
    ),
    'description': """
Odoo 20 Asset Management
========================

Register what the company owns, depreciate it and take it off the books.

Key features
------------
* Linear, degressive, degressive then linear, or no depreciation
* Number of entries, ending date or yearly rate, with prorata temporis
* Assets created from vendor bills, refunds or any journal items
* Depreciation board made of journal entries, each posted on its date
* Pause and resume, change of duration, re-evaluation and value increase
* Sale and disposal of an asset or of a part of it, net or gross
* Acquisition entry for the assets entered by hand
* Asset groups, custom properties and standard categories
* Depreciation Schedule in PDF and Assets Analysis

This module is based on "Odoo Assets Management" (om_account_asset) by
Odoo Mates and Odoo SA, published under LGPL-3.
""",
    'author': 'Alligator Infosoft, Odoo Mates, Odoo SA',
    'website': 'https://alligatorinfosoft.com/',
    'maintainer': 'Alligator Infosoft',
    'support': 'sales@alligatorinfosoft.com',
    'license': 'LGPL-3',
    'depends': ['account'],
    'data': [
        'security/ir.access.csv',
        'wizard/asset_modify_views.xml',
        'wizard/asset_pause_views.xml',
        'wizard/asset_sell_views.xml',
        'wizard/asset_depreciation_schedule_views.xml',
        'wizard/asset_activate_views.xml',
        'wizard/asset_create_from_lines_views.xml',
        'wizard/asset_acquisition_views.xml',
        'views/account_asset_views.xml',
        'views/asset_group_views.xml',
        'views/account_move_views.xml',
        'views/asset_category_views.xml',
        'views/account_account_views.xml',
        'views/product_views.xml',
        'views/res_config_settings_views.xml',
        'report/report_style.xml',
        'report/account_asset_report_views.xml',
        'report/report_depreciation_schedule.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'algtr_asset_management/static/src/js/asset_delete_confirmation.js',
        ],
    },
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
