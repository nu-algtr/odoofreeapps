# Odoo 18 Asset Management (`algtr_asset_management`)

Asset register for Odoo 18, Community or Enterprise. Depends on `account` only. License: LGPL-3.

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

Based on [*Odoo 18 Assets Management* (`om_account_asset`) 1.4.8](https://apps.odoo.com/apps/modules/18.0/om_account_asset)
by Odoo Mates and Odoo SA, LGPL-3. Modified by Alligator Infosoft, December 2026.

### Changes from `om_account_asset`

- `account.asset.group` is `account.asset.asset.group`, `asset.modify` is `account.asset.asset.modify` and
  `account.move.asset_ids` is `depreciable_asset_ids`: the original names are also used by `account_asset` of Odoo
  Enterprise.
- Depreciation entries are always posted. They stayed in draft unless *Auto-Confirm Assets* was set on the category.
- Grouped entries: one per month, on the date chosen for its month and at the end of the month for late ones, with the
  analytic distribution of each asset. There was a single entry dated today, with the analytic of the first asset.
- The monthly revenue of a deferred revenue line follows a change of its price or currency.
- A period of zero months is refused for every method, also without depreciation.
- Selling, modifying and generating entries are for the Accounting administrator, who also sees the asset category of the
  products. The button that creates an entry is hidden from users who may only read assets.
- The assets, their categories and *Generate Assets Entries* are together under Configuration, Accounting. The Accounting
  menu of Odoo keeps its original access rights.
- An asset sold before the end of its life is depreciated up to the sale, and the gain or loss is the price less the value
  left. That value was depreciated first, so the whole price was a gain. An asset disposed of without a sale still
  depreciates the value left.
- A sold or disposed asset shows a residual value of zero, like its book value.
- The labels of the expense, gain and loss accounts were next to the wrong fields on the category.
- Removed: overrides that Odoo 18 never calls, an unused stylesheet, the migrations of the original module and the link to
  its Excel add-on.

Do not install it in the same database as `om_account_asset`: they share most model names.

Deferred revenue categories (type *Sale*) have logic but no menu, as in the original module.

## Tests

    odoo-bin -d <db> -i algtr_asset_management --test-tags /algtr_asset_management --stop-after-init
