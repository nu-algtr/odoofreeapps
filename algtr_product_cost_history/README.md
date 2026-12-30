# Product Cost History

Records every change of a product or lot cost in Odoo 19, with the reason behind it.

**Menu:** Inventory > Reporting > Cost History (Inventory Administrators)

## What it does

- One line per cost change: previous cost, new cost, change, percentage, reason, reference and user
- Covers manual changes, average cost and FIFO updates, vendor bills, landed costs and lot costs
- "Cost Changes" button on products and variants
- Cost at Date, step chart, pivot table and Excel export of the current filter

## How it works

`standard_price` is the field every cost change goes through. The app records a line in
`product.cost.history` when it is written on `product.product` or `stock.lot`. Context keys set
around `stock.move._action_done()` and `_set_value()` tell which move caused the change.

`date_end` on each line holds the date of the next change, so the cost at a date is a plain search.

## Earlier changes

On installation, manual changes are read from `product.value` and average costs are replayed from the
stock moves. The first 200 products are done during the installation and the rest by a scheduled
action that switches itself off.

- FIFO costs and automatic lot costs cannot be rebuilt. They start with one opening line.
- Receipts are replayed with their current value, so a later vendor bill counts from the receipt date.
- If the calculated cost differs from the real one, a "Recalculation" line closes the gap.

## Tests

    odoo-bin -d <db> -i algtr_product_cost_history --test-tags /algtr_product_cost_history

License: LGPL-3. Support: sales@alligatorinfosoft.com. Website: https://alligatorinfosoft.com/
