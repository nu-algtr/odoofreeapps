# Odoo 19 Asset Management (`algtr_asset_management`)

Asset register for Odoo 19, Community or Enterprise. Depends on `account` only. License: LGPL-3.

## Features

- Depreciation board: linear, degressive, degressive then linear, or none; by number of entries, ending date or
  yearly rate; prorata temporis; constant periods or by days.
- Assets created when a vendor bill is posted, from the category of the product, of the bill line or of the account;
  one asset per line or per unit; refunds create negative assets.
- One asset from several journal items (*Create Asset* in the actions of the journal items).
- Pause and resume, change of duration, re-evaluation, activation, sale, disposal and cancellation.
- Entries posted every day by a scheduled action, or up to a date with *Generate Assets Entries*.
- Depreciation Schedule (PDF) and Assets Analysis (pivot and graph).

## Credits

Includes code by Odoo Mates and Odoo SA, LGPL-3. Modified by Alligator Infosoft, December 2026.

## Notes

- Do not install it in the same database as another community asset module that uses the same model names.
- It can be installed next to `account_asset` of Odoo Enterprise: the model names they would share are different here.
- Deferred revenue categories (type *Sale*) have logic but no menu.

## Tests

    odoo-bin -d <db> -i algtr_asset_management --test-tags /algtr_asset_management --stop-after-init
