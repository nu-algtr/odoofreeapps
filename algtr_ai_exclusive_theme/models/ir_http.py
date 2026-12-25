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
Executive Theme - HTTP
Serves the dark asset bundle according to the user's colour-scheme cookie
(kept in sync by the frontend service with each user's choice).
"""

from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def color_scheme(self):
        if request and hasattr(request, 'httprequest'):
            scheme = request.httprequest.cookies.get('color_scheme')
            if scheme in ('dark', 'light'):
                return scheme
        return super().color_scheme()
