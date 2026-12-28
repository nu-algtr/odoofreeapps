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
#    Full text: https://www.odoo.com/documentation/20.0/legal/licenses.html#odoo-apps
#
###############################################################################

{
    'name': 'Executive Theme',
    'version': '20.0.1.5.1',
    'category': 'Themes/Backend',
    'summary': 'Odoo backend theme: modern home screen & app launcher with full dark mode + dark palette customization, custom colors, wallpaper, quick app search and drag-and-drop app ordering',
    'description': """
Executive Theme
=================

A modern, customizable home screen for Odoo 20 with theme color management and 
personalized app organization.

Features
--------

**Custom Home Screen Dashboard**
- Clean, Enterprise-style home: a responsive grid of every installed app
- Optional greeting and search bar, per user (user menu > Home)
- Drag and drop to reorder apps (saved per user)
- Custom background images: one for light mode, one for dark mode
- Wallpaper gallery: thirteen bundled backgrounds, one click to apply to the light or the dark mode
- Smooth animations and transitions

**Theme Color Customization**
- Brand color (logo, links)
- Primary color (buttons, selections)
- Info, Success, Warning, Danger colors
- Navbar background and text colors
- Home app names text color

**Full Backend Dark Mode**
- Complete dark recompilation of the Odoo backend (not just the navbar)
- Light / Dark / System switch, per user, right in the user menu
- Fully customizable dark palette (brand, primary, semantic colours, navbar)
- Enterprise-style polish (radii, shadows, inputs, tabs) in light and dark

**Smart Navigation**
- Desktop: Arrow-based navigation between Home and apps
- Mobile: Native sidebar toggle preserved
- Seamless state management across page loads
- Clean home by default: Ctrl+K (or just typing) opens the menu search ("/")
- User menu > Home: each user can turn on the greeting and the home search bar
- Website: the editors' apps grid on the live site becomes a "Go to Home" arrow back to the backend (when the Website app is installed)

**Technical Highlights**
- Built with OWL (Odoo Web Library) components
- SCSS-based color theming with live preview
- User-specific app ordering stored in database
- Clean, documented codebase

Configuration
-------------
Go to Settings → Executive Theme to customize:
- Upload custom background images (light and dark) or open the wallpaper gallery
- Adjust all theme colors
- Reset colors to defaults

Compatibility
-------------
- Odoo 20.0 Community Edition only
- Not compatible with Odoo Enterprise or Odoo.sh (Odoo.sh runs Enterprise)
- All standard Odoo Community modules

Website: https://alligatorinfosoft.com/
    """,
    'author': 'Alligator Infosoft',
    'maintainer': 'Alligator Infosoft',
    'website': 'https://alligatorinfosoft.com/',
    'support': 'sales@alligatorinfosoft.com',
    'license': 'OPL-1',
    'price': 00.00,
    'currency': 'USD',
    'depends': ['web', 'base'],
    'data': [
        'security/ir.access.csv',
        'views/webclient_templates.xml',
        'views/home_screen_views.xml',
        'views/wallpaper_wizard_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        # Enterprise-copy: Bootstrap-level overrides (radii, shadows, inputs,
        # tabs...) — before the core's bootstrap_overridden, !default wins.
        'web._assets_backend_helpers': [
            (
                'before',
                'web/static/src/scss/bootstrap_overridden.scss',
                'algtr_ai_exclusive_theme/static/src/scss/bootstrap_overridden_ht.scss'
            ),
        ],
        'web._assets_primary_variables': [
            ('prepend', 'algtr_ai_exclusive_theme/static/src/scss/colors.scss'),
            (
                'before',
                'algtr_ai_exclusive_theme/static/src/scss/colors.scss',
                'algtr_ai_exclusive_theme/static/src/scss/colors_light.scss'
            ),
        ],
        # Full backend dark mode: the dark palette recompiles the backend and
        # the overrides fix the components that don't pick it up.
        'web.assets_web_dark': [
            (
                'after',
                'algtr_ai_exclusive_theme/static/src/scss/colors.scss',
                'algtr_ai_exclusive_theme/static/src/scss/colors_dark.scss'
            ),
            # Enterprise-copy dark: inverted tint/shade (every derived hover,
            # subtle bg and emphasis flips correctly) + dark Bootstrap pins.
            (
                'after',
                'web/static/lib/bootstrap/scss/_functions.scss',
                'algtr_ai_exclusive_theme/static/src/scss/bs_functions_overridden_ht.dark.scss'
            ),
            (
                'before',
                'algtr_ai_exclusive_theme/static/src/scss/bootstrap_overridden_ht.scss',
                'algtr_ai_exclusive_theme/static/src/scss/bootstrap_overridden_ht.dark.scss'
            ),
            'algtr_ai_exclusive_theme/static/src/scss/dark_overrides.scss',
        ],
        # Website front-end: the editors' apps grid becomes a "Go to Home"
        # arrow. Client-side so ``website`` stays an optional dependency, in
        # the minimal (eager) bundle so it applies before the page shows it.
        'web.assets_frontend_minimal': [
            'algtr_ai_exclusive_theme/static/src/js/frontend_home_arrow.js',
        ],
        'web.assets_frontend_lazy': [
            ('remove', 'algtr_ai_exclusive_theme/static/src/js/frontend_home_arrow.js'),
        ],
        'web.assets_backend': [
            'algtr_ai_exclusive_theme/static/src/scss/home_screen_colors.scss',
            'algtr_ai_exclusive_theme/static/src/scss/home_screen.scss',
            'algtr_ai_exclusive_theme/static/src/scss/enterprise_base.scss',
            'algtr_ai_exclusive_theme/static/src/scss/color_field.scss',
            'algtr_ai_exclusive_theme/static/src/scss/color_settings.scss',
            'algtr_ai_exclusive_theme/static/src/xml/navbar.xml',
            'algtr_ai_exclusive_theme/static/src/xml/home_screen.xml',
            'algtr_ai_exclusive_theme/static/src/xml/color_field.xml',
            'algtr_ai_exclusive_theme/static/src/xml/color_scheme_menu.xml',
            'algtr_ai_exclusive_theme/static/src/xml/home_prefs_menu.xml',
            'algtr_ai_exclusive_theme/static/src/js/home_menu_service.js',
            'algtr_ai_exclusive_theme/static/src/js/navbar_patch.js',
            'algtr_ai_exclusive_theme/static/src/js/webclient_patch.js',
            'algtr_ai_exclusive_theme/static/src/js/home_screen.js',
            'algtr_ai_exclusive_theme/static/src/js/color_field.js',
            'algtr_ai_exclusive_theme/static/src/js/color_scheme_service.js',
            'algtr_ai_exclusive_theme/static/src/js/color_scheme_menu.js',
            'algtr_ai_exclusive_theme/static/src/js/home_prefs_menu.js',
        ],
    },
    # Store gallery (first image = card thumbnail). Lead with the designed banner,
    # matching the Pro / Dashboard / Website listings; screenshots follow.
    'images': [
        'static/description/banner.png',
        'static/description/theme_screenshot.png',
        'static/description/screenshot_dark.png',
        'static/description/screenshot_dark_home.png',
        'static/description/screenshot_dark_colors.png',
        'static/description/screenshot_wallpapers_light.png',
        'static/description/screenshot_1_screenshot.png',
        'static/description/screenshot_2.png',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'uninstall_hook': '_uninstall_cleanup',
}
