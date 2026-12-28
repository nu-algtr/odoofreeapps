from datetime import date

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestAssetFixes(AccountTestInvoicingCommon):
    """ What this module does differently from om_account_asset, the module it is based on. """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Account = cls.env['account.account']
        cls.asset_account = Account.create({'code': 'FIX1', 'name': 'Equipment', 'account_type': 'asset_fixed'})
        cls.accumulated_account = Account.create({
            'code': 'FIX2', 'name': 'Accumulated Depreciation', 'account_type': 'asset_fixed'})
        cls.expense_account = Account.create({
            'code': 'FIX3', 'name': 'Depreciation Expense', 'account_type': 'expense_depreciation'})
        cls.category = cls._create_category()

    @classmethod
    def _create_category(cls, **vals):
        return cls.env['account.asset.category'].create({
            'name': 'Equipment',
            'type': 'purchase',
            'journal_id': cls.company_data['default_journal_misc'].id,
            'account_asset_id': cls.asset_account.id,
            'account_depreciation_id': cls.accumulated_account.id,
            'account_depreciation_expense_id': cls.expense_account.id,
            'method_number': 12,
            'method_period': 1,
            'date_first_depreciation': 'last_day_period',
            **vals,
        })

    def _create_asset(self, category=None, **vals):
        asset = self.env['account.asset.asset'].create({
            'name': 'Laptop',
            'category_id': (category or self.category).id,
            'value': 1200.0,
            'date': date(2025, 1, 1),
            'method_number': 12,
            'method_period': 1,
            'date_first_depreciation': 'last_day_period',
            **vals,
        })
        asset.validate()
        return asset

    def test_entries_are_posted_without_auto_confirm(self):
        """ Auto-Confirm is about the assets created by bills: it does not leave the entries in draft. """
        self.assertFalse(self.category.open_asset)
        asset = self._create_asset()
        self.env['account.asset.asset'].compute_generated_entries(date(2025, 2, 28))
        self.assertEqual(asset.depreciation_line_ids.move_id.mapped('state'), ['posted'] * 2)
        self.assertEqual(asset.value_residual, 1000.0)

    def test_grouped_entries_by_month_and_analytic(self):
        category = self._create_category(name='Grouped', group_entries=True)
        plan = self.env['account.analytic.plan'].create({'name': 'Departments'})
        analytic_a, analytic_b = self.env['account.analytic.account'].create([
            {'name': 'A', 'plan_id': plan.id}, {'name': 'B', 'plan_id': plan.id}])
        first = self._create_asset(category, analytic_distribution={str(analytic_a.id): 100})
        second = self._create_asset(category, value=2400.0, analytic_distribution={str(analytic_b.id): 100})
        third = self._create_asset(category, value=600.0, analytic_distribution={str(analytic_a.id): 100})
        mid_month = self._create_asset(
            category, value=120.0, date_first_depreciation='manual',
            first_depreciation_manual_date=date(2025, 3, 10))

        self.env['account.asset.asset'].compute_generated_entries(date(2025, 3, 15))

        moves = (first | second | third | mid_month).depreciation_line_ids.move_id.sorted('date')
        # January and February are late: booked in their own month; March on the date chosen
        self.assertEqual(moves.mapped('date'), [date(2025, 1, 31), date(2025, 2, 28), date(2025, 3, 15)])
        self.assertEqual(set(moves.mapped('state')), {'posted'})
        expense = moves[0].line_ids.filtered(lambda line: line.account_id == self.expense_account)
        self.assertEqual(
            {tuple(line.analytic_distribution): line.balance for line in expense},
            {(str(analytic_a.id),): 150.0, (str(analytic_b.id),): 200.0})
        self.assertEqual(moves[2].amount_total, 10.0)

        # nothing is booked twice
        self.assertFalse(self.env['account.asset.asset'].compute_generated_entries(date(2025, 3, 15)))

    def test_customer_invoice_with_several_deferred_lines(self):
        revenue = self._create_category(name='Subscription', type='sale', prorata=True)
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_a.id,
            'invoice_date': date(2025, 1, 15),
            'invoice_line_ids': [Command.create({
                'name': name, 'price_unit': price, 'asset_category_id': revenue.id, 'tax_ids': [],
            }) for name, price in (('One', 1200.0), ('Two', 2400.0))],
        })
        self.assertEqual(invoice.invoice_line_ids.mapped('asset_mrr'), [100.0, 200.0])
        self.assertEqual(set(invoice.invoice_line_ids.mapped('asset_end_date')), {date(2025, 12, 31)})
        invoice.invoice_line_ids[0].price_unit = 600.0
        self.assertEqual(invoice.invoice_line_ids.mapped('asset_mrr'), [50.0, 200.0])

    def test_period_of_zero_months_is_refused(self):
        with self.assertRaises(ValidationError):
            self._create_category(method_period=0)
        with self.assertRaises(ValidationError):
            self._create_asset(method_period=0, method_time='end', method_end=date(2025, 12, 31))
        asset = self._create_asset(method_time='end', method_end=date(2025, 12, 31))
        with self.assertRaises(ValidationError):
            asset.method_period = 0

    def test_accounting_administrator_can_use_the_wizards(self):
        """ In Odoo Community the administrator of Invoicing does not have "Show Full Accounting Features". """
        self.category.account_asset_loss_id = self.expense_account
        manager = new_test_user(self.env, 'asset_manager', groups='account.group_account_manager')
        asset = self._create_asset().with_user(manager)
        env = asset.env
        env['asset.depreciation.confirmation.wizard'].with_context(asset_type='purchase').create({
            'date': date(2025, 1, 31)}).asset_compute()
        self.assertEqual(asset.entry_count, 1)
        env['account.asset.asset.modify'].with_context(active_id=asset.id).create({
            'name': 'Longer', 'method_number': 23, 'method_period': 1}).modify()
        self.assertEqual(len(asset.depreciation_line_ids), 23)
        env['asset.sell'].create({'asset_id': asset.id, 'action': 'dispose', 'date': date(2025, 1, 31)}).action_confirm()
        self.assertEqual(asset.state, 'close')

    def test_billing_user_posts_a_bill_with_an_asset(self):
        self.category.write({'open_asset': True, 'date_first_depreciation': 'manual'})
        billing = new_test_user(self.env, 'asset_billing', groups='account.group_account_invoice')
        bill = self.env['account.move'].with_user(billing).create({
            'move_type': 'in_invoice',
            'partner_id': self.partner_a.id,
            'invoice_date': date(2025, 1, 15),
            'invoice_line_ids': [Command.create({
                'name': 'Laptop', 'price_unit': 1000.0, 'account_id': self.asset_account.id,
                'asset_category_id': self.category.id, 'tax_ids': []})],
        })
        bill.action_post()
        self.assertEqual(bill.depreciable_asset_ids.state, 'open')
        self.assertEqual(bill.depreciable_asset_ids.first_depreciation_manual_date, date(2025, 1, 15))

    def _sell(self, asset, price, day):
        gain, loss = self.env['account.account'].create([
            {'code': 'FIX4', 'name': 'Gain on Disposal', 'account_type': 'income_other'},
            {'code': 'FIX5', 'name': 'Loss on Disposal', 'account_type': 'expense'}])
        self.category.write({'account_asset_gain_id': gain.id, 'account_asset_loss_id': loss.id})
        invoice = self.init_invoice('out_invoice', amounts=[price], taxes=[], invoice_date=day, post=True)
        self.env['asset.sell'].create({
            'asset_id': asset.id, 'action': 'sell', 'date': day, 'sale_invoice_ids': [Command.set(invoice.ids)],
        }).action_confirm()
        balances = {line.account_id: line.balance for line in asset.disposal_move_id.line_ids}
        self.assertEqual(asset.state, 'close')
        self.assertEqual(balances.pop(invoice.invoice_line_ids.account_id), price)
        self.assertEqual(balances.pop(self.asset_account), -asset.value)
        return balances, gain, loss

    def test_early_sale_gain_is_against_the_value_left(self):
        asset = self._create_asset()
        balances, gain, _loss = self._sell(asset, 450.0, date(2025, 9, 30))
        # 900 depreciated in nine months: 300 left, sold for 450
        self.assertEqual(asset.disposal_result, 150.0)
        self.assertEqual(balances, {self.accumulated_account: 900.0, gain: -150.0})
        self.assertEqual(asset.depreciation_line_ids.mapped('amount'), [100.0] * 9)
        self.assertEqual(set(asset.depreciation_line_ids.move_id.mapped('state')), {'posted'})
        # nothing left in the asset, and the schedule says what was sold
        self.assertEqual((asset.value_residual, asset.book_value), (0.0, 0.0))
        movements = asset._get_depreciation_movements(date(2025, 1, 1), date(2025, 12, 31))
        self.assertEqual(movements['depreciation_charge'], 900.0)
        self.assertEqual(movements['cost_disposals'] - movements['depreciation_disposals'], 300.0)
        self.assertEqual(movements['nbv_closing'], 0.0)

    def test_early_sale_in_the_middle_of_a_period(self):
        asset = self._create_asset()
        balances, _gain, loss = self._sell(asset, 400.0, date(2025, 6, 15))
        # five months and half of June: 650 left, sold for 400
        self.assertEqual(asset.disposal_result, -250.0)
        self.assertEqual(balances, {self.accumulated_account: 550.0, loss: 250.0})
        last = asset.depreciation_line_ids.sorted('depreciation_date')[-1]
        self.assertEqual((last.depreciation_date, last.amount), (date(2025, 6, 15), 50.0))

    def test_sale_of_a_paused_asset_with_salvage_value(self):
        asset = self._create_asset(value=1400.0, salvage_value=200.0)
        asset.pause(date(2025, 3, 31))
        balances, gain, _loss = self._sell(asset, 1150.0, date(2025, 8, 31))
        # three months depreciated, none while on hold: 1100 left, salvage value included
        self.assertEqual(asset.disposal_result, 50.0)
        self.assertEqual(balances, {self.accumulated_account: 300.0, gain: -50.0})

    def test_accounting_administrator_sees_the_menus(self):
        manager = new_test_user(self.env, 'asset_menus', groups='account.group_account_manager')
        visible = self.env['ir.ui.menu'].with_user(manager)._visible_menu_ids()
        menus = self.env['ir.model.data'].search([
            ('module', '=', 'algtr_asset_management'), ('model', '=', 'ir.ui.menu')])
        self.assertEqual(len(menus), 6)
        for menu in self.env['ir.ui.menu'].browse(menus.mapped('res_id')):
            path = menu.complete_name
            while menu:
                self.assertIn(menu.id, visible, path)
                menu = menu.parent_id
