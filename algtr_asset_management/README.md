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

Based on [*Odoo 20 Assets Management* (`om_account_asset`) 2.4.16](https://apps.odoo.com/apps/modules/20.0/om_account_asset)
by Odoo Mates and Odoo SA, LGPL-3. Modified by Alligator Infosoft, December 2026.

### Changes from `om_account_asset`

- `account.asset.group` is `account.asset.asset.group`, `asset.modify` is `account.asset.asset.modify` and
  `account.move.asset_ids` is `depreciable_asset_ids`: the original names are also used by `account_asset` of Odoo
  Enterprise.
- An asset sold or disposed of with entries still waiting for their date (a date in the future, or a paused asset) is
  depreciated up to that date first. Those entries were deleted, so the gain or loss was wrong.
- Assets created from bills are named after the product and the description of the line.
- A sold or disposed asset shows a residual value and a book value of zero.
- The *Assets* menu is under Configuration, Accounting, and the asset accounts have their own block in the settings: both
  were hidden from the administrators of Odoo Community. The analytic distribution of the categories is shown to the
  users of Analytic Accounting only: the others got an access error.
- A bookkeeper can post or reverse the entry that closes or reopens an asset. The buttons changing an asset are hidden
  from the users who may only read it.
- *Create Standard Categories* leaves an account empty when the chart has no depreciation account, instead of
  suggesting another one.
- A period of zero months is refused. The end date of a bill line follows the yearly rate of its category.
- Texts are translated without error for users who have no language set.
- Removed: the links to other apps of Odoo Mates, an unused stylesheet and the migrations of the original module.

Do not install it in the same database as `om_account_asset`: they share most model names.

Deferred revenue categories (type *Sale*) have logic but no menu, as in the original module.

### Upgrade from the Odoo 19 version

Back up the database first. `migrations/20.0.2.0.0` turns the lines of the former depreciation board into journal
entries: the entries already posted are kept, the missing ones are created. Posted entries that grouped several assets
stay in the books, and the share of each asset becomes its *Depreciated at Import*. The gain and loss accounts of the
categories move to the settings of the company. Entries can no longer be grouped by category.

## Tests

    odoo-bin -d <db> -i algtr_asset_management --test-tags /algtr_asset_management --stop-after-init
