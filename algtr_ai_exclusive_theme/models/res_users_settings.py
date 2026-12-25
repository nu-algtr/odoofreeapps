# -*- coding: utf-8 -*-
###############################################################################
#
#    Alligator Infosoft
#    Copyright (C) 2026-TODAY Alligator Infosoft
#    Author: Alligator Infosoft (sales@alligatorinfosoft.com)
#
#    This module is licensed under the Odoo Proprietary License v1.0
#    (OPL-1). You may not copy, modify, distribute or sell this
#    software without a valid license purchased from Alligator Infosoft.
#    Full text: https://www.odoo.com/documentation/19.0/legal/licenses.html#odoo-apps
#
###############################################################################

"""
Executive Theme - User Settings
Per-user colour scheme (Light / Dark / System) for the backend dark mode.
"""

from odoo import fields, models


class ResUsersSettings(models.Model):
    _inherit = 'res.users.settings'

    # The base home is an Enterprise clone: the theme extras only show
    # when the user turns them on (Theme settings > Personal).
    ht_home_hero = fields.Boolean(string='Home Greeting Block', default=False)
    ht_home_tools = fields.Boolean(string='Home Search Bar', default=False)

    color_scheme = fields.Selection(
        selection=[
            ('light', 'Light'),
            ('dark', 'Dark'),
            ('auto', 'System'),
            # Dark within a per-user time window (e.g. 19:00–07:00). The
            # window fields + UI live in the Pro theme; the base service
            # still resolves the value so the schemes stay in one place.
            ('schedule', 'Scheduled'),
        ],
        string='Color Scheme',
        default='light',
    )
