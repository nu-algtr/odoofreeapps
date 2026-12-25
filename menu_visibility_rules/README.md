# Menu Visibility Rules

Hide Odoo 18 menus by user or by group. Depends on `base` only, so it runs on
Community and Enterprise.

## Use

**Rules**: Settings > Users & Companies > Menu Visibility Rules. Choose the
menus to hide, then the users or groups. Exceptions win over the rule. Archive
a rule to show its menus again.

**One user**: open the user and use the Hidden Menus tab. *Copy to other users*
adds these menus to other users, or replaces theirs.

**One menu**: in developer mode, Settings > Technical > User Interface > Menu
Items shows who a menu is hidden from.

Users see the change after reloading the page.

## Behaviour

* Sub-menus are hidden with their parent, including those installed later.
* A folder with no entry left is hidden.
* A group includes the users who get it through another group. For example, a
  rule on a "User" group also covers its managers, unless you add an exception.
* Administrators (Settings access) always see every menu.
* Users with the "Access Rights" administration level can manage rules.

Hiding a menu does **not** change access rights. Records stay reachable by
link, search or API for users who have access to them. Protect data with groups
and record rules.

## Tests

    odoo-bin -d <test_db> -i menu_visibility_rules --test-tags /menu_visibility_rules --stop-after-init
