{
    'name': 'Product Cost History',
    'version': '19.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': (
        'Every product cost change in one place: manual changes, average cost '
        'updates from receipts, FIFO and lot costs, with Excel export.'
    ),
    'description': """
Product Cost History for Odoo 19
================================

See when a product cost changed, by how much, and what caused it.

Key features
------------
* Manual changes and automatic changes (AVCO and FIFO) in one list
* Previous cost, new cost, change and percentage on every line
* The receipt, delivery or valuation update behind each automatic change
* Past manual and average cost changes rebuilt when the app is installed
* The cost of every product on any past date
* Line chart, pivot table and Excel export of the filtered list
* Separate history per company and per lot
* Read-only for everyone, visible to Inventory Administrators
""",
    'author': 'Alligator Infosoft',
    'website': 'https://alligatorinfosoft.com/',
    'maintainer': 'Alligator Infosoft',
    'support': 'sales@alligatorinfosoft.com',
    'license': 'LGPL-3',
    'depends': ['stock_account'],
    'external_dependencies': {'python': ['xlsxwriter']},
    'data': [
        'security/ir.model.access.csv',
        'security/product_cost_history_security.xml',
        'data/ir_cron_data.xml',
        'wizard/product_cost_at_date_views.xml',
        'views/product_cost_history_views.xml',
        'views/product_views.xml',
    ],
    'assets': {
        'web.assets_backend_lazy': [
            'algtr_product_cost_history/static/src/cost_history_graph.js',
        ],
    },
    'images': ['static/description/banner.png'],
    'post_init_hook': '_post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
