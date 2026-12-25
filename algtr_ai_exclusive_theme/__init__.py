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


from . import controllers
from . import models


def _uninstall_cleanup(env):
    """Clean up color assets on module uninstall"""
    try:
        env['res.config.settings']._reset_light_color_assets()
    except Exception:
        pass
    try:
        env['res.config.settings']._reset_dark_color_assets()
    except Exception:
        pass
