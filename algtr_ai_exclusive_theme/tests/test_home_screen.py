from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestHomeScreen(TransactionCase):

    def test_app_order_is_private(self):
        owner = new_test_user(self.env, 'home_owner')
        other = new_test_user(self.env, 'home_other')
        order = self.env['home.app.sequence'].with_user(owner).create({
            'user_id': owner.id, 'menu_id': self.env.ref('base.menu_administration').id, 'sequence': 1})
        order.sequence = 2
        self.assertFalse(self.env['home.app.sequence'].with_user(other).search([('user_id', '=', owner.id)]))
        with self.assertRaises(AccessError):
            order.with_user(other).sequence = 3
