import io
from datetime import datetime, timedelta
from unittest.mock import patch
from zipfile import ZipFile

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged

from odoo.addons.algtr_product_cost_history.models.product_cost_history import PARAM_DATE


@tagged('post_install', '-at_install')
class TestProductCostHistory(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.History = cls.env['product.cost.history']
        cls.categs = {
            method: cls.env['product.category'].create({
                'name': method, 'property_cost_method': method,
            }) for method in ('standard', 'average', 'fifo')
        }
        cls.supplier_location = cls.env.ref('stock.stock_location_suppliers')
        cls.customer_location = cls.env.ref('stock.stock_location_customers')
        cls.stock_location = cls.env['stock.warehouse'].search(
            [('company_id', '=', cls.env.company.id)], limit=1).lot_stock_id
        cls.manager = new_test_user(
            cls.env, 'cost_manager',
            groups='stock.group_stock_manager,product.group_product_manager,base.group_allow_export')

    def _product(self, method='standard', **vals):
        return self.env['product.product'].create({
            'name': f'Product {method}', 'is_storable': True,
            'categ_id': self.categs[method].id, **vals,
        })

    def _move(self, product, quantity, value=None, out=False, lot=None):
        """Done move; for a receipt, ``value`` is its total value."""
        source, dest = self.supplier_location, self.stock_location
        if out:
            source, dest = self.stock_location, self.customer_location
        move = self.env['stock.move'].create({
            'product_id': product.id, 'product_uom_qty': quantity, 'product_uom': product.uom_id.id,
            'location_id': source.id, 'location_dest_id': dest.id,
        })
        move._action_confirm()
        move.move_line_ids.unlink()
        self.env['stock.move.line'].create({
            'move_id': move.id, 'product_id': product.id, 'quantity': quantity,
            'location_id': source.id, 'location_dest_id': dest.id, 'lot_id': lot.id if lot else False,
        })
        move.picked = True
        move._action_done()
        if value is not None:
            move.value_manual = value
        return move

    def _lines(self, product, lot=False):
        return self.History.search([
            ('product_id', '=', product.id), ('lot_id', '=', lot.id if lot else False),
        ], order='date, id')

    def _costs(self, product, lot=False):
        return [(line.old_cost, line.new_cost) for line in self._lines(product, lot)]

    def _rebuild(self, product):
        self._lines(product).unlink()
        self.History.search([('product_id', '=', product.id)]).unlink()
        self.env['ir.config_parameter'].set_param(
            PARAM_DATE, fields.Datetime.to_string(fields.Datetime.now() + timedelta(minutes=1)))
        self.History._backfill_products(product)
        return self._lines(product)

    def assertChained(self, lines):
        for line, following in zip(lines, lines[1:]):
            self.assertEqual(line.new_cost, following.old_cost)
            self.assertEqual(line.date_end, following.date)
        self.assertFalse(lines[-1].date_end)

    def test_manual_change(self):
        product = self._product(standard_price=10)
        product.with_user(self.manager).standard_price = 12
        product.standard_price = 12
        lines = self._lines(product)
        self.assertEqual(self._costs(product), [(0, 10), (10, 12)])
        self.assertEqual(lines.mapped('source'), ['opening', 'manual'])
        self.assertEqual(lines[1].user_id, self.manager)
        self.assertAlmostEqual(lines[1].change_percent, 0.2)
        self.assertChained(lines)

    def test_template_change(self):
        template = self.env['product.template'].create({'name': 'Template', 'standard_price': 5})
        template.standard_price = 6
        self.assertEqual(self._costs(template.product_variant_id), [(0, 5), (5, 6)])
        self.assertEqual(template.cost_history_count, 2)
        self.assertEqual(template.product_variant_id.cost_history_count, 2)

    def test_no_cost_no_line(self):
        self.assertFalse(self._lines(self._product()))

    def test_average(self):
        product = self._product('average')
        move_1 = self._move(product, 10, 100)
        move_2 = self._move(product, 10, 200)
        self._move(product, 5, out=True)
        self.assertEqual(product.standard_price, 15)
        lines = self._lines(product)
        self.assertChained(lines)
        self.assertEqual(lines[-1].new_cost, 15)
        self.assertEqual(lines.move_id, move_1 | move_2)

    def test_fifo(self):
        product = self._product('fifo')
        self._move(product, 10, 100)
        self._move(product, 10, 200)
        self._move(product, 10, out=True)
        lines = self._lines(product)
        self.assertEqual(product.standard_price, 20)
        self.assertEqual(lines[-1].new_cost, 20)
        self.assertEqual(lines[-1].source, 'move')
        self.assertChained(lines)

    def test_lot(self):
        product = self._product('average', tracking='lot', lot_valuated=True, standard_price=10)
        lot = self.env['stock.lot'].create({'name': 'L1', 'product_id': product.id})
        lot.standard_price = 12
        lot.standard_price = 12
        self.assertEqual(self._costs(product, lot), [(0, 10), (10, 12)])
        product.standard_price = 20
        self.assertEqual(self._costs(product, lot)[-1], (12, 20))
        self.assertEqual(self._lines(product, lot)[-1].source, 'manual')
        self._move(product, 10, 300, lot=lot)
        self.assertEqual(self._lines(product, lot)[-1].new_cost, lot.standard_price)
        self.assertChained(self._lines(product, lot))
        self.assertChained(self._lines(product))

    def test_companies(self):
        company = self.env['res.company'].create({'name': 'Other'})
        product = self._product(standard_price=10)
        product.with_company(company).standard_price = 50
        lines = self._lines(product)
        self.assertEqual({(l.company_id, l.old_cost, l.new_cost) for l in lines}, {
            (self.env.company, 0, 10), (company, 0, 50)})
        self.assertFalse(any(lines.mapped('date_end')))
        visible = self.History.with_user(self.manager).search([('product_id', '=', product.id)])
        self.assertEqual(visible.company_id, self.env.company)

    def test_rebuild_average(self):
        """The rebuilt history ends on the cost Odoo calculated, with no correction line."""
        product = self._product('average')
        start = fields.Datetime.now() - timedelta(days=20)
        steps = [(10, 100, False), (10, 200, False), (25, None, True), (10, 300, False), (4, None, True),
                 (10, 150, False)]
        for index, (quantity, value, out) in enumerate(steps):
            move = self._move(product, quantity, out=out)
            move.date = start + timedelta(days=index)
            if value:
                move.value_manual = value
        product._update_standard_price()
        cost = product.standard_price
        lines = self._rebuild(product)
        self.assertAlmostEqual(lines[-1].new_cost, cost, 2)
        self.assertNotIn('recompute', lines.mapped('source'))
        self.assertEqual(lines[0].new_cost, 10)
        self.assertEqual(lines[1].new_cost, 15)
        self.assertEqual(lines[1].date, start + timedelta(days=1))
        self.assertTrue(all(lines.mapped('is_rebuilt')))
        self.assertChained(lines)

    def test_rebuild_manual(self):
        product = self._product(standard_price=10)
        product.standard_price = 12
        self.assertEqual(
            self.env['product.value'].search([('product_id', '=', product.id)], order='date', limit=1).date,
            datetime.min)
        lines = self._rebuild(product)
        self.assertEqual(self._costs(product), [(0, 10), (10, 12)])
        self.assertGreater(lines[0].date.year, 2000)
        self.assertChained(lines)

    def test_rebuild_fifo_opening(self):
        product = self._product('fifo')
        self._move(product, 10, 100)
        lines = self._rebuild(product)
        self.assertEqual([(l.source, l.new_cost) for l in lines], [('opening', 10)])

    def test_rebuild_joins_live_lines(self):
        product = self._product(standard_price=10)
        self._lines(product).unlink()
        self.env['ir.config_parameter'].set_param(
            PARAM_DATE, fields.Datetime.to_string(fields.Datetime.now()))
        product.standard_price = 15
        self.History._backfill_products(product)
        self.assertEqual(self._costs(product), [(0, 10), (10, 15)])
        self.assertChained(self._lines(product))

    def test_rebuild_in_batches(self):
        products = self.env['product.product'].create(
            [{'name': f'Batch {i}', 'standard_price': i + 1} for i in range(5)])
        self.History.search([]).unlink()
        path = 'odoo.addons.algtr_product_cost_history.models.product_cost_history.BACKFILL_BATCH'
        with patch(path, 2):
            self.History._start_backfill()
            self.assertTrue(self.History._get_backfill_products())
            while self.History._backfill_next_batch():
                pass
        for product in products:
            self.assertEqual(self._costs(product), [(0, product.standard_price)])

    def test_cost_at_date(self):
        product = self._product(standard_price=10)
        product.standard_price = 12
        first, second = self._lines(product)
        first.write({'date': '2025-01-01', 'date_end': '2025-06-01'})
        second.date = '2025-06-01'
        for date, expected in (('2025-03-01', first), ('2025-06-01', second), ('2024-01-01', self.History)):
            wizard = self.env['product.cost.at.date'].with_user(self.manager).with_context(
                cost_history_domain=[('product_id', '=', product.id)]).create({'date': date})
            self.assertEqual(self.History.search(wizard.action_open()['domain']), expected)

    def test_read_only(self):
        product = self._product(standard_price=10)
        line = self._lines(product).with_user(self.manager)
        self.assertEqual(line.new_cost, 10)
        with self.assertRaises(AccessError):
            line.unlink()
        with self.assertRaises(AccessError):
            line.write({'new_cost': 1})
        user = new_test_user(self.env, 'cost_user', groups='stock.group_stock_user')
        with self.assertRaises(AccessError):
            line.with_user(user).read(['new_cost'])
        # Users without access to the history can still work with products.
        product.with_user(user).web_read({'display_name': {}, 'standard_price': {}})

    def test_export(self):
        product = self._product(name='=1+1', standard_price=10)
        product.standard_price = 12
        self._product(name='Not exported', standard_price=33)
        action = self.History.with_user(self.manager).with_context(
            active_domain=[('product_id', '=', product.id), ('source', '=', 'manual')]).action_export_xlsx()
        attachment = self.env['ir.attachment'].browse(int(action['url'].split('/')[3].split('?')[0]))
        with ZipFile(io.BytesIO(attachment.raw)) as archive:
            strings = archive.read('xl/sharedStrings.xml').decode()
            sheet = archive.read('xl/worksheets/sheet1.xml').decode()
        self.assertIn('=1+1', strings)
        self.assertNotIn('Not exported', strings)
        self.assertEqual(sheet.count('<row '), 2)
        self.assertNotIn('<f>', sheet)

    def test_delete_product(self):
        product = self._product(standard_price=10)
        self.env['product.value'].search([('product_id', '=', product.id)]).unlink()
        line = self._lines(product)
        product.unlink()
        self.assertFalse(line.exists())

    def test_purchase_and_bill(self):
        if 'purchase.order' not in self.env or 'purchase_stock' not in self.env.registry._init_modules:
            self.skipTest('purchase_stock is not installed')
        product = self._product('average', supplier_taxes_id=False, purchase_method='receive')
        vendor = self.env['res.partner'].create({'name': 'Vendor'})
        orders = self.env['purchase.order']
        for price in (10, 20):
            order = self.env['purchase.order'].create({'partner_id': vendor.id, 'order_line': [
                Command.create({'product_id': product.id, 'product_qty': 10, 'price_unit': price})]})
            order.button_confirm()
            order.picking_ids.move_ids.quantity = 10
            order.picking_ids.move_ids.picked = True
            order.picking_ids.button_validate()
            orders |= order
        lines = self._lines(product)
        self.assertEqual(self._costs(product), [(0, 10), (10, 15)])
        self.assertEqual(lines.mapped('source'), ['move', 'move'])
        self.assertIn(orders[1].name, lines[1].reference)
        self.assertIn(orders[1].picking_ids.name, lines[1].reference)

        if not self.env['account.journal'].search_count([('type', '=', 'purchase')]):
            return
        orders[1].action_create_invoice()
        bill = orders[1].invoice_ids
        bill.invoice_date = fields.Date.today()
        bill.invoice_line_ids.price_unit = 30
        bill.action_post()
        self.assertEqual(self._costs(product)[-1], (15, 20))
        self.assertEqual(self._lines(product)[-1].source, 'revaluation')
