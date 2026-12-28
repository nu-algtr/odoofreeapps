# Is Customer Is Vendor

Review customers and vendors, number them and lock approved details in Odoo 20.
Depends on `contacts`, `mail` and `account`.

## Configuration

Settings > General Settings > Partner Settings:

* **Partner Approvers**: the users who may approve, per company. Nothing can be
  approved until at least one approver is set.
* **Partner Codes**: the sequences used for customer and vendor codes. Two
  sequences are included (`C00001`, `V00001`).

Users with **Partner Approval > Allow Partner Set to Draft** can reset an
approved partner without being approvers.

## Behaviour

* Contacts are always created as draft. Creating or importing one as approved
  runs the normal approval checks.
* The approval status changes only through the buttons or the *Approve Partners*
  action of the list.
* A customer or vendor needs a country before approval.
* A missing customer or vendor code is drawn from its sequence on approval.
* The fields of an approved partner are locked on the server, also for imports
  and the API. The list is in `res.partner._approved_locked_fields()`; extend it
  to lock more fields.
* Server code that must change an approved partner uses
  `partner._bypass_approved_lock().write(vals)`.
* The contact persons and bank accounts of an approved partner are read-only on
  the form but not locked on the server, because Odoo writes them from other
  screens.
* When importing contacts, **Bank Name** and **Account Number** create the bank
  account.

## Changes in the Odoo 20 version

* The vendor code is shown in front of the name with the `show_identifier`
  context key, which replaces `show_vat`.
* Odoo 20 has its own BIC/SWIFT field on bank accounts. `swift_code` now holds
  the same value and is no longer shown twice.
* Odoo 20 replaced the company registry with additional identifiers; these are
  locked on approved partners.
* Odoo 20 has no Individual / Company switch. It decides from the Tax ID whether
  a contact is a company.

## Tests

    odoo-bin -d <test_db> -i algtr_is_customer_is_vendor --test-tags /algtr_is_customer_is_vendor --stop-after-init
