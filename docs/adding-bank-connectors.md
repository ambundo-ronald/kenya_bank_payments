# Adding Kenyan Bank Connectors

The app supports two extension levels.

## Configuration-only REST banks

Use `kenya_bank_payments.providers.generic.GenericBankConnector` when the bank accepts a conventional JSON REST request and returns predictable fields.

Configure these fields on **Kenya Bank Provider**:

- `Base URL`
- `Token URL or Path`
- `Collection Request Path`
- `Dynamic QR Path`
- `Disbursement Request Path`
- `Status Query Path`
- `Client ID`, `Client Secret`, `API Key`
- `Callback Secret`

Callbacks should POST JSON to:

```text
/api/method/kenya_bank_payments.api.callback?provider=PROVIDER-NAME&token=CALLBACK-SECRET
```

## Bank-specific connector classes

Create a class inheriting from `BaseBankConnector` when a bank needs custom payload names, signatures, encryption, certificates, or unusual callback formats.

```python
from kenya_bank_payments.providers.base import BaseBankConnector


class MyBankConnector(BaseBankConnector):
    provider_code = "MYBANK"

    def build_collection_payload(self, tx):
        return {
            "amount": tx.amount,
            "mobile": tx.phone_number,
            "reference": tx.name,
            "callback": self.provider.callback_url,
        }

    def normalize_callback(self, payload):
        data = super().normalize_callback(payload)
        data["external_reference"] = payload.get("bank_ref")
        return data
```

Then set **Connector Class** on the provider to the dotted path of the new class.

## Reconciliation matching

Incoming collections reconcile to Customer Payment Entries. Matching order:

1. `account_reference`
2. `merchant_reference`
3. `invoice_number`

The app checks submitted Sales Invoices, submitted Sales Orders, then Customer names. If no Customer is found, the transaction remains unreconciled for manual correction.
