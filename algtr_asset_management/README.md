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

Based on [*Odoo 19 Assets Management* (`om_account_asset`) 1.4.8](https://apps.odoo.com/apps/modules/19.0/om_account_asset)
by Odoo Mates and Odoo SA, LGPL-3. Modified by Alligator Infosoft, December 2026.

### Changes from `om_account_asset`

- `account.asset.group` is `account.asset.asset.group`, `asset.modify` is `account.asset.asset.modify` and
  `account.move.asset_ids` is `depreciable_asset_ids`: the original names are also used by `account_asset` of Odoo
  Enterprise.
- Depreciation entries are always posted. They stayed in draft unless *Auto-Confirm Assets* was set on the category.
- Grouped entries: one per month, on the date chosen for its month and at the end of the month for late ones, with the
  analytic distribution of each asset. There was a single entry dated today, with the analytic of the first asset.
- Customer invoices with several deferred revenue lines no longer fail.
- A period of zero months is refused. With an ending date it never finished computing.
- The Accounting administrator can sell, modify and generate entries on Odoo Community without "Show Full Accounting
  Features", and sees the asset category of the products. These actions are hidden from users who may only read assets.
- Billing users can post a bill whose assets are confirmed at once.
- *Generate Assets Entries* is under Configuration, Accounting, next to the assets. The Accounting menu it was in is hidden
  from the administrators of Odoo Community.
- An asset sold before the end of its life is depreciated up to the sale, and the gain or loss is the price less the value
  left. That value was depreciated first, so the whole price was a gain. An asset disposed of without a sale still
  depreciates the value left.
- A sold or disposed asset shows a residual value and a book value of zero.
- The labels of the expense, gain and loss accounts were next to the wrong fields on the category.
- Removed: overrides of methods that Odoo 19 no longer has, an unused stylesheet, the migrations of the original
  module and the link to its Excel add-on.

Do not install it in the same database as `om_account_asset`: they share most model names.

Deferred revenue categories (type *Sale*) have logic but no menu, as in the original module.

## Tests

    odoo-bin -d <db> -i algtr_asset_management --test-tags /algtr_asset_management --stop-after-init
