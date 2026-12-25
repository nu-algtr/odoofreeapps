from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPartnerViews(TransactionCase):

    def test_views_load(self):
        partner = self.env['res.partner']
        form = partner.get_view(self.env.ref('base.view_partner_form').id, 'form')['arch']
        for name in ('button_approve_partner', 'is_customer', 'industry_id', 'mobile'):
            self.assertIn(f'name="{name}"', form)
        partner.get_view(self.env.ref('base.view_partner_tree').id, 'list')
        partner.get_view(self.env.ref('base.view_res_partner_filter').id, 'search')

    def test_mobile_is_locked(self):
        partner = self.env['res.partner'].create({'name': 'Acme'})
        self.assertIn('mobile', partner._approved_locked_fields())
        for name in partner._approved_locked_fields():
            if name in ('team_id', 'property_product_pricelist',
                        'property_stock_customer', 'property_stock_supplier'):
                continue  # owned by sale, product and stock
            self.assertIn(name, partner._fields)

    def test_titles_come_from_base(self):
        title = self.env.ref('base.res_partner_title_mister')
        partner = self.env['res.partner'].create({'name': 'Joe', 'title': title.id})
        self.assertEqual(partner.title, title)
