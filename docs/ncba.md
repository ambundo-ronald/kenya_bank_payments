# NCBA Setup Notes

Use the built-in connector:

```text
kenya_bank_payments.providers.ncba.NCBABankConnector
```

Create a **Kenya Bank Provider** with:

- `Provider Code`: `NCBA`
- `Merchant/Paybill/Till Account`: your NCBA paybill, till, or merchant account
- `Client ID`, `Client Secret`, and any API key issued by NCBA
- Sandbox or production base URL and endpoint paths supplied during onboarding
- A `Callback Secret` shared with NCBA as part of the callback URL

Supported surfaces in the scaffold:

- Paybill/till push notifications through the callback endpoint
- STK or collection initiation through `initiate_collection`
- Dynamic QR initiation through `initiate_dynamic_qr`
- Transaction status polling through `Status Query Path`

NCBA onboarding documents normally contain environment-specific URLs, credentials, and IP/callback approval requirements. Keep those values in **Kenya Bank Provider** rather than hard-coding them in the connector.
