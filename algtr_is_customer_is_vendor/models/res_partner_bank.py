from odoo import fields, models


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    # Odoo 20 has its own BIC/SWIFT field on the bank account: same value.
    swift_code = fields.Char(related='bank_bic', string='Swift Code', readonly=False)
