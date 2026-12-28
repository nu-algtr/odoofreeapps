from odoo import _, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    activity_workday_enabled = fields.Boolean(
        related='company_id.activity_workday_enabled', readonly=False)
    activity_workday_basis = fields.Selection(
        related='company_id.activity_workday_basis', readonly=False, required=True)
    activity_workday_weekend = fields.Selection(
        related='company_id.activity_workday_weekend', readonly=False, required=True)
    # Read-only: Employees already has an editable field for it on this form, and
    # two of them would overwrite each other on save.
    activity_workday_calendar_id = fields.Many2one(
        related='company_id.resource_calendar_id', string='Current Working Hours')
    activity_workday_calendar_type = fields.Selection(
        related='company_id.resource_calendar_id.calendar_type')

    def action_activity_workday_holidays(self):
        """ Public holidays that count for this company. """
        self.ensure_one()
        company = self.company_id
        domain = [('resource_id', '=', False), ('company_id', 'in', [company.id, False])]
        if company.activity_workday_basis == 'company':
            domain.append(('calendar_id', 'in', [company.resource_calendar_id.id, False]))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Public Holidays'),
            'res_model': 'resource.calendar.leaves',
            'view_mode': 'list,form',
            'domain': domain,
            'context': {'default_company_id': company.id},
        }
