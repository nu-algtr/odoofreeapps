from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPartnerApproval(TransactionCase):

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

    def test_ask_for_approval(self):
        self.env.company.partner_approver_ids = self.approver
        self.partner.with_user(self.user).button_ask_partner_approval()
        self.assertEqual(self.partner.state, 'draft')
        self.assertIn(self.approver, self.partner.activity_ids.user_id)
        self._approve()
        self.assertFalse(self.partner.activity_ids)
