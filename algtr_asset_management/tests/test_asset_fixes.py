from datetime import date, timedelta

from freezegun import freeze_time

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

    def _autopost(self, until):
        with freeze_time(until):
            self.env['account.move'].search([
                ('state', '=', 'draft'), ('auto_post', '!=', 'no'), ('date', '<=', until)])._post()

    def _board(self, asset):
        return asset._get_board_moves().sorted(lambda move: (move.date, move.id))

    @freeze_time('2024-12-15')
    def test_entries_are_posted_without_auto_confirm(self):
        """ Auto-Confirm is about the assets created by bills: it does not leave the entries in draft. """
        self.assertFalse(self.category.open_asset)
        asset = self._create_asset()
        self._autopost('2025-02-28')
        self.assertEqual(self._board(asset).mapped('state'), ['posted'] * 2 + ['draft'] * 10)
        self.assertEqual(asset.value_residual, 1000.0)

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

    @freeze_time('2025-02-15')
    def test_accounting_administrator_can_use_the_wizards(self):
        """ In Odoo Community the administrator of Invoicing does not have "Show Full Accounting Features". """
        self.env.company.asset_loss_account_id = self.expense_account
        manager = new_test_user(self.env, 'asset_manager', groups='account.group_account_manager')
        asset = self._create_asset().with_user(manager)
        env = asset.env
        self.assertEqual(asset.entry_count, 1)
        env['account.asset.asset.modify'].with_context(active_id=asset.id).create({
            'note': 'Longer', 'method_number': 23, 'method_period': 1, 'date': date(2025, 1, 31)}).modify()
        self.assertEqual(len(asset.depreciation_move_ids), 23)
        env['asset.pause'].create({'asset_id': asset.id, 'date': date(2025, 1, 31)}).action_apply()
        env['asset.pause'].create({'asset_id': asset.id, 'date': date(2025, 2, 10)}).action_apply()
        env['asset.sell'].create({'asset_id': asset.id, 'action': 'dispose', 'date': date(2025, 2, 15)}).action_confirm()
        self.assertEqual(asset.state, 'close')

    @freeze_time('2024-12-15')
    def test_bookkeeper_posts_the_last_entry(self):
        """ Posting or reversing a depreciation entry updates its asset, which a bookkeeper may not change. """
        asset = self._create_asset()
        self._autopost('2025-11-30')
        user = new_test_user(self.env, 'asset_bookkeeper', groups='account.group_account_user')
        last = self._board(asset)[-1].with_user(user)
        with freeze_time('2025-12-31'):
            last._post()
            self.assertEqual(asset.state, 'close')
            last._reverse_moves(cancel=True)
        self.assertEqual(asset.state, 'open')

    @freeze_time('2025-01-20')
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

    def test_bulk_confirmation_creates_the_assets(self):
        """ Confirming bills from their list calls _post, not action_post. """
        bill = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner_a.id,
            'invoice_date': date(2025, 1, 15),
            'invoice_line_ids': [Command.create({
                'name': 'Laptop', 'price_unit': 1000.0, 'account_id': self.asset_account.id,
                'asset_category_id': self.category.id, 'tax_ids': []})],
        })
        bill.action_validate_moves_with_confirmation()
        self.assertEqual(bill.state, 'posted')
        self.assertEqual(bill.depreciable_asset_ids.mapped('value'), [1000.0])

    def test_asset_is_named_after_the_product_and_description(self):
        """ The name of a bill line is empty, or only the description, when the line has a product. """
        product = self.env['product.product'].create({'name': 'Workbench', 'default_code': 'WB'})
        product.asset_category_id = self.category
        bill = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner_a.id,
            'invoice_date': date(2025, 1, 15),
            'invoice_line_ids': [Command.create({
                'product_id': product.id, 'name': name, 'price_unit': 1000.0,
                'asset_category_id': self.category.id, 'account_id': self.asset_account.id, 'tax_ids': [],
            }) for name in (False, 'Two metres')],
        })
        bill.action_post()
        self.assertEqual(bill.depreciable_asset_ids.sorted('id').mapped('name'),
                         ['[WB] Workbench', '[WB] Workbench\nTwo metres'])
        self.assertEqual(set(bill.depreciable_asset_ids.mapped('code')), {'[WB] Workbench'})
        wizard = self.env['asset.create.from.lines'].create({
            'line_ids': [Command.set(bill.invoice_line_ids[:1].ids)]})
        self.assertEqual(wizard.name, '[WB] Workbench')

    @freeze_time('2024-12-15')
    def test_last_entry_posted_in_bulk_closes_the_asset(self):
        asset = self._create_asset()
        with freeze_time('2025-12-31'):
            asset.depreciation_move_ids._post()
        self.assertEqual(asset.state, 'close')

    def test_confirmation_is_tracked(self):
        asset = self._create_asset()
        message = asset.message_ids.filtered(lambda message: message.subject == 'Asset created')
        self.assertEqual(message.message_type, 'tracking')
        self.assertIn('Number of Depreciations', message.body)

    def _sell(self, asset, price, day):
        gain, loss = self.env['account.account'].create([
            {'code': 'FIX4', 'name': 'Gain on Disposal', 'account_type': 'income_other'},
            {'code': 'FIX5', 'name': 'Loss on Disposal', 'account_type': 'expense'}])
        self.env.company.write({'asset_gain_account_id': gain.id, 'asset_loss_account_id': loss.id})
        invoice = self.init_invoice('out_invoice', amounts=[price], taxes=[], invoice_date=day, post=True)
        self.env['asset.sell'].create({
            'asset_id': asset.id, 'action': 'sell', 'date': day, 'sale_invoice_ids': [Command.set(invoice.ids)],
        }).action_confirm()
        balances = {line.account_id: line.balance for line in asset.disposal_move_id.line_ids}
        self.assertEqual(asset.state, 'close')
        self.assertEqual(balances.pop(invoice.invoice_line_ids.account_id), price)
        self.assertEqual(balances.pop(self.asset_account), -asset.value)
        return balances, gain, loss

    @freeze_time('2024-12-15')
    def test_early_sale_gain_is_against_the_value_left(self):
        asset = self._create_asset()
        balances, gain, _loss = self._sell(asset, 450.0, date(2025, 9, 30))
        # 900 depreciated in nine months: 300 left, sold for 450
        self.assertEqual(asset.disposal_result, 150.0)
        self.assertEqual(balances, {self.accumulated_account: 900.0, gain: -150.0})
        self.assertEqual(self._board(asset).mapped('asset_depreciation_amount'), [100.0] * 9)
        # nothing left in the asset
        self.assertEqual((asset.value_residual, asset.book_value), (0.0, 0.0))

    @freeze_time('2024-12-15')
    def test_early_sale_in_the_middle_of_a_period(self):
        asset = self._create_asset()
        balances, _gain, loss = self._sell(asset, 400.0, date(2025, 6, 15))
        # five months and half of June: 650 left, sold for 400
        self.assertEqual(asset.disposal_result, -250.0)
        self.assertEqual(balances, {self.accumulated_account: 550.0, loss: 250.0})

    def test_sale_of_a_paused_asset_with_salvage_value(self):
        with freeze_time('2025-03-20'):
            asset = self._create_asset(value=1400.0, salvage_value=200.0)
            asset.pause(date(2025, 3, 31))
        self.assertEqual(self._board(asset)[-1].state, 'draft')
        with freeze_time('2025-08-31'):
            # the entry of March is still waiting for its date to be processed
            balances, gain, _loss = self._sell(asset, 1150.0, date(2025, 8, 31))
        # three months depreciated, none while on hold: 1100 left, salvage value included
        self.assertEqual(asset.disposal_result, 50.0)
        self.assertEqual(balances, {self.accumulated_account: 300.0, gain: -50.0})

    @freeze_time('2024-12-15')
    def test_longer_life_with_prorata_adds_no_extra_entry(self):
        """ 84 months made 96: 96 entries, each on the last day of its month. """
        asset = self._create_asset(value=8400.0, method_number=84, prorata=True, date=date(2025, 1, 1))
        self._autopost('2025-11-30')
        with freeze_time('2025-11-30'):
            self.env['account.asset.asset.modify'].with_context(active_id=asset.id).create({
                'note': 'Longer', 'method_number': 96, 'method_period': 1, 'date': date(2025, 11, 30)}).modify()
        board = self._board(asset)
        self.assertEqual(len(board), 96)
        self.assertAlmostEqual(sum(board.mapped('asset_depreciation_amount')), 8400.0)
        self.assertFalse([day for day in board.mapped('date') if (day + timedelta(days=1)).day != 1])

    def test_standard_categories_suggest_no_wrong_account(self):
        """ Without depreciation accounts in the chart, the user chooses them. """
        Account = self.env['account.account']
        domain = [('company_ids', 'in', self.env.company.id), '|', ('name', 'ilike', 'deprec'), ('name', 'ilike', 'amorti')]
        wizard = self.env['asset.standard.categories'].new({})
        self.assertNotIn(wizard.account_asset_id, Account.search(domain))
        self.assertIn(self.accumulated_account, Account.search(domain))
        self.assertIn('epreciation', wizard.account_depreciation_id.name)
        self.assertEqual(wizard.account_depreciation_expense_id.account_type, 'expense_depreciation')
        for account in Account.search(domain):
            account.name = 'Other'
        Account.search([('account_type', '=', 'expense_depreciation')]).account_type = 'expense'
        wizard = self.env['asset.standard.categories'].new({})
        self.assertFalse(wizard.account_depreciation_id)
        self.assertFalse(wizard.account_depreciation_expense_id)

    def test_accounting_administrator_sees_the_menus(self):
        manager = new_test_user(self.env, 'asset_menus', groups='account.group_account_manager')
        visible = self.env['ir.ui.menu'].with_user(manager)._visible_menu_ids()
        menus = self.env['ir.model.data'].search([
            ('module', '=', 'algtr_asset_management'), ('model', '=', 'ir.ui.menu')])
        self.assertEqual(len(menus), 5)
        for menu in self.env['ir.ui.menu'].browse(menus.mapped('res_id')):
            path = menu.complete_name
            while menu:
                self.assertIn(menu.id, visible, path)
                menu = menu.parent_id
