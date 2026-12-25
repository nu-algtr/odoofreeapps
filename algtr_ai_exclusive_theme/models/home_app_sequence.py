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
Executive Theme - App Sequence Model
Stores user-specific app ordering for the home screen.
"""

from odoo import models, fields


class HomeAppSequence(models.Model):
    """Stores the custom order of apps per user in the home screen."""

    _name = 'home.app.sequence'
    _description = 'Home Screen App Sequence'
    _order = 'sequence, id'

    user_id = fields.Many2one(
        'res.users',
        string='User',
        required=True,
        ondelete='cascade',
        index=True
    )
    menu_id = fields.Many2one(
        'ir.ui.menu',
        string='Menu/App',
        required=True,
        ondelete='cascade'
    )
    sequence = fields.Integer(string='Sequence', default=10)

    _user_menu_unique = models.Constraint(
        'unique(user_id, menu_id)',
        'Each app can only have one sequence per user!',
    )
