# Kenya Bank Payments

Frappe/ERPNext v16 app for connecting Kenyan bank payment rails in a provider-neutral way.

This app follows the Frappe v16 packaging pattern used by `frappe-mpsa-payments`
`version-16`: v16 dependencies are declared in `pyproject.toml`, ERPNext custom
fields are created from an `after_migrate` hook, and Desk scripts extend Sales
Invoice, POS Invoice, and Payment Request.

The app is structured like a Frappe payments integration:

- Configure each bank in **Kenya Bank Provider**.
- Receive bank push notifications through `/api/method/kenya_bank_payments.api.callback`.
- Store all inbound and outbound events in **Kenya Bank Transaction**.
- Reconcile received collections into ERPNext **Payment Entry** records.
- Add bank-specific behavior through connector classes under `kenya_bank_payments/providers`.

## Current connector coverage

- Generic configurable REST connector.
- NCBA connector scaffold for paybill/till/STK/dynamic-QR style integrations. Endpoint paths and credentials remain configurable because NCBA issues environment-specific URLs and credentials during onboarding.

## Install in a Bench

Copy this folder into `frappe-bench/apps`, then run:

```bash
bench --site your-site install-app kenya_bank_payments
bench --site your-site migrate
```

If publishing to GitHub, keep the ERPNext v16 target branch explicit:

```bash
bench get-app --branch version-16 https://github.com/your-org/kenya_bank_payments.git
```

## Add a Bank

1. Create a **Kenya Bank Provider** record.
2. Set `Connector Class` to `kenya_bank_payments.providers.generic.GenericBankConnector` for simple REST APIs, or create a provider class inheriting from `BaseBankConnector`.
3. Enter token/payment/status endpoint paths and credentials.
4. Set `Callback Secret` and share the callback URL with the bank:

```text
https://your-site/api/method/kenya_bank_payments.api.callback?provider=PROVIDER-NAME&token=CALLBACK-SECRET
```

## Accounting

Collections are reconciled as `Receive` Payment Entries against Customers. The app tries to match `account_reference`, `merchant_reference`, or `invoice_number` to submitted Sales Invoices or Sales Orders, then falls back to creating an unallocated payment for the matched Customer.
