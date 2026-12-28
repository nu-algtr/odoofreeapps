from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, new_test_user, tagged

from odoo.addons.mail.tests.common import MailCase


@tagged('post_install', '-at_install')
class TestPartnerApproval(MailCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        groups = 'base.group_user,base.group_partner_manager'
        cls.user = new_test_user(cls.env, 'pe_user', groups=groups)
        cls.approver = new_test_user(cls.env, 'pe_approver', groups=groups)
        cls.resetter = new_test_user(
            cls.env, 'pe_resetter',
            groups=groups + ',algtr_is_customer_is_vendor.group_partner_set_to_draft')
        cls.reader = new_test_user(cls.env, 'pe_reader', groups='base.group_user')
        cls.env.company.partner_approver_ids = cls.approver | cls.reader
        cls.partner = cls.env['res.partner'].create({
            'name': 'Acme', 'is_customer': True, 'is_vendor': True,
            'country_id': cls.env.ref('base.us').id,
        })

    def _approve(self):
        self.partner.with_user(self.approver).button_approve_partner()

    def test_round_trip(self):
        self._approve()
        self.assertEqual(self.partner.state, 'approved')
        self.assertTrue(self.partner.is_approved)
        self.assertEqual(self.partner.approver_user_id, self.approver)
        self.assertTrue(self.partner.customer_code)
        self.assertTrue(self.partner.vendor_code)
        with self.assertRaises(UserError):
            self.partner.with_user(self.user).write({'name': 'X'})
        with self.assertRaises(UserError):
            self.partner.with_user(self.user).button_draft()
        self.partner.with_user(self.resetter).button_draft()
        self.assertEqual(self.partner.state, 'draft')
        self.assertFalse(self.partner.approver_user_id)
        self.partner.with_user(self.user).write({'name': 'X'})

    def test_non_approver_cannot_approve(self):
        for context in ({}, {'force_approve': True}, {'skip_approved_lock': True}):
            with self.assertRaises(UserError):
                self.partner.with_user(self.user).with_context(
                    **context).button_approve_partner()

    def test_approver_needs_write_access(self):
        with self.assertRaises(AccessError):
            self.partner.with_user(self.reader).button_approve_partner()

    def test_direct_status_write_refused(self):
        partner = self.partner.with_user(self.user)
        for vals in ({'state': 'approved'}, {'is_approved': True},
                     {'approver_user_id': self.user.id}):
            for context in ({}, {'skip_approved_lock': True}, {'import_file': True}):
                with self.assertRaises(UserError):
                    partner.with_context(**context).write(vals)
        self._approve()
        with self.assertRaises(UserError):
            partner.write({'state': 'draft', 'name': 'X'})

    def test_context_key_does_not_open_lock(self):
        self._approve()
        with self.assertRaises(UserError):
            self.partner.with_user(self.user).with_context(
                skip_approved_lock=True).write({'name': 'X'})
        self.partner._bypass_approved_lock().write({'name': 'Y'})
        self.assertEqual(self.partner.name, 'Y')

    def test_unchanged_status_write_allowed(self):
        self._approve()
        self.partner.with_user(self.user).write({
            'state': 'approved', 'is_approved': True,
            'approver_user_id': self.approver.id, 'comment': 'note'})

    def test_create_approved(self):
        for context in ({}, {'import_file': True}, {'force_approve': True}):
            for vals in ({'state': 'approved'}, {'is_approved': True}):
                with self.assertRaises(UserError):
                    self.env['res.partner'].with_user(self.user).with_context(
                        **context).create({'name': 'New', **vals})
        partner = self.env['res.partner'].with_user(self.approver).with_context(
            import_file=True).create({'name': 'New', 'state': 'approved'})
        self.assertEqual(partner.state, 'approved')
        self.assertEqual(partner.approver_user_id, self.approver)

    def test_default_context_cannot_approve(self):
        partner = self.env['res.partner'].with_user(self.user).with_context(
            default_state='approved', default_is_approved=True).create({'name': 'New'})
        self.assertEqual(partner.state, 'draft')
        self.assertFalse(partner.is_approved)

    def test_approval_requires_country(self):
        self.partner.country_id = False
        with self.assertRaises(ValidationError):
            self._approve()

    def test_identifiers_locked(self):
        self._approve()
        with self.assertRaises(UserError):
            self.partner.with_user(self.user).write({'additional_identifiers': {'EU_VAT': 'BE0477472701'}})

    def test_codes_use_configured_sequence(self):
        sequence = self.env['ir.sequence'].create({'name': 'Custom', 'prefix': 'CUST-', 'padding': 3})
        self.env['res.config.settings'].create({'partner_customer_sequence_id': sequence.id}).execute()
        self._approve()
        self.assertEqual(self.partner.customer_code, 'CUST-001')
        self.assertTrue(self.partner.vendor_code.startswith('V0'))

    def test_import_creates_bank_account(self):
        partner = self.env['res.partner'].with_user(self.user).with_context(import_file=True).create({
            'name': 'Imported', 'bank_name': 'Test Bank', 'account_no': '00123456789'})
        self.assertEqual(partner.bank_ids.account_number, '00123456789')
        self.assertEqual(partner.bank_ids.bank_name, 'Test Bank')
        partner.bank_ids.bank_bic = 'GEBABEBB'
        self.assertEqual(partner.bank_ids.swift_code, 'GEBABEBB')

    def test_display_name(self):
        self._approve()
        name = self.partner.with_context(show_identifier=True).display_name
        self.assertTrue(name.startswith(f'[{self.partner.vendor_code}] Acme'), name)
        name = self.partner.with_context(show_code_city=True).display_name
        self.assertTrue(name.startswith(f'[{self.partner.customer_code}] Acme'), name)

    def test_ask_for_approval(self):
        self.approver.email = 'approver@example.com'
        self.partner.with_user(self.user).button_ask_partner_approval()
        self.assertEqual(self.partner.activity_ids.user_id, self.approver | self.reader)
        self._approve()
        self.assertFalse(self.partner.activity_ids)

    def test_ask_twice(self):
        self.approver.email = 'approver@example.com'
        for _i in range(2):
            self.partner.with_user(self.user).button_ask_partner_approval()
        self.assertEqual(len(self.partner.activity_ids), 2, 'One activity for each approver')

    def test_one_mail_per_approver(self):
        self.approver.write({'email': 'approver@example.com', 'notification_type': 'email'})
        with self.mock_mail_gateway():
            self.partner.with_user(self.user).with_context(
                mail_activity_quick_update=True).button_ask_partner_approval()
        mails = [mail for mail in self._mails if 'approver@example.com' in str(mail['email_to'])]
        self.assertEqual(len(mails), 1)

    def test_approval_keeps_other_activities(self):
        call = self.partner.activity_schedule(
            'mail.mail_activity_data_todo', user_id=self.user.id, summary='Call about the contract', automated=False)
        self.partner.with_user(self.user).button_ask_partner_approval()
        self._approve()
        self.assertEqual(self.partner.activity_ids, call)

    def test_company_details_reach_approved_contacts(self):
        contact = self.env['res.partner'].create({'name': 'Contact', 'parent_id': self.partner.id})
        contact.with_user(self.approver).button_approve_partner()
        industry = self.env['res.partner.industry'].create({'name': 'Test industry'})
        self.partner.with_user(self.user).write({'vat': 'US-TEST-1', 'industry_id': industry.id})
        self.assertEqual(contact.vat, self.partner.vat)
        self.assertEqual(contact.industry_id, industry)
        with self.assertRaises(UserError):
            contact.with_user(self.user).write({'vat': 'US-TEST-2'})

    def test_contact_cannot_change_approved_company(self):
        contact = self.env['res.partner'].create({'name': 'Contact', 'parent_id': self.partner.id})
        self._approve()
        with self.assertRaises(UserError):
            contact.with_user(self.user).write({'vat': 'US-TEST-3'})

    def test_mass_approval(self):
        other = self.partner.copy({'name': 'Second'})
        self.env['partner.approve.button'].with_user(self.approver).with_context(
            active_ids=(self.partner | other).ids).create({}).approve_multi_partners()
        self.assertEqual((self.partner | other).mapped('state'), ['approved', 'approved'])

    def test_form(self):
        with Form(self.env['res.partner'].with_user(self.user), 'base.view_partner_form') as form:
            form.name = 'From the form'
            form.is_customer = True
            form.title = self.env['res.partner.title'].search([], limit=1)
        partner = form.record
        self.assertEqual(partner.state, 'draft')
        partner.country_id = self.env.ref('base.us')
        partner.with_user(self.approver).button_approve_partner()
        with self.assertRaises(AssertionError), Form(partner.with_user(self.user), 'base.view_partner_form') as form:
            form.name = 'Changed'
