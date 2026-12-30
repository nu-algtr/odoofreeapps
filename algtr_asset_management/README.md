# Odoo 20 Asset Management (`algtr_asset_management`)

Asset register for Odoo 20. Depends on `account` only. License: LGPL-3.

## Features

- Depreciation board made of journal entries, each posted on its date: linear, degressive, degressive then linear, or
  none; by number of entries, ending date or yearly rate; prorata temporis; constant periods or by days.
- The amount of a draft entry can be changed on the board: the next entries take the difference.
- Assets created when a vendor bill is posted, from the category of the product, of the bill line or of the account;
  one asset per line or per unit; refunds create negative assets.
- One asset from several journal items (*Create Asset* in the actions of the journal items).
- Acquisition entry for an asset entered by hand.
- Pause and resume, change of duration, re-evaluation, value increase as a linked asset, activation, cancellation.
- Sale or disposal of an asset, or of a part of it, booked net (gain or loss) or gross (proceeds and cost).
- Smart buttons between assets, bills, categories, value increases, refunds and disposal entries.
- Depreciation Schedule (PDF) and Assets Analysis (pivot and graph).

## Configuration

- Categories: *Invoicing > Configuration > Accounting > Asset Categories*, by hand or with *Create Standard Categories*.
- Gain, loss, proceeds and cost accounts: *Invoicing > Configuration > Settings > Assets*.

## Credits

Includes code by Odoo Mates and Odoo SA, LGPL-3. Modified by Alligator Infosoft, December 2026.

## Notes

- Do not install it in the same database as another community asset module that uses the same model names.
- It can be installed next to `account_asset` of Odoo Enterprise: the model names they would share are different here.
- Deferred revenue categories (type *Sale*) have logic but no menu.

### Upgrade from the Odoo 19 version

Back up the database first. `migrations/20.0.2.0.0` turns the lines of the former depreciation board into journal
entries: the entries already posted are kept, the missing ones are created. Posted entries that grouped several assets
stay in the books, and the share of each asset becomes its *Depreciated at Import*. The gain and loss accounts of the
categories move to the settings of the company. Entries can no longer be grouped by category.

## Tests

    odoo-bin -d <db> -i algtr_asset_management --test-tags /algtr_asset_management --stop-after-init
