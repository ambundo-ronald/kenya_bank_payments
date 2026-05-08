from kenya_bank_payments.providers.base import BaseBankConnector
from kenya_bank_payments.utils import normalize_phone


class NCBABankConnector(BaseBankConnector):
    provider_code = "NCBA"

    def build_collection_payload(self, tx):
        return {
            "merchantReference": tx.account_reference or tx.name,
            "amount": tx.amount,
            "phoneNumber": normalize_phone(tx.phone_number),
            "callbackUrl": self.provider.callback_url,
            "transactionReference": tx.name,
            "accountNumber": self.provider.merchant_account,
        }

    def build_disbursement_payload(self, tx):
        return {
            "transactionReference": tx.name,
            "amount": tx.amount,
            "destinationAccount": tx.account_number,
            "callbackUrl": self.provider.callback_url,
            "narration": tx.reference_name or tx.name,
        }

    def build_dynamic_qr_payload(self, tx):
        return {
            "merchantReference": tx.account_reference or tx.name,
            "amount": tx.amount,
            "callbackUrl": self.provider.callback_url,
            "transactionReference": tx.name,
            "accountNumber": self.provider.merchant_account,
        }

    def normalize_callback(self, payload):
        data = super().normalize_callback(payload)
        data.update(
            {
                "external_reference": data.get("external_reference")
                or self.pick(payload, "bankReference", "transactionReference", "receiptNo"),
                "merchant_reference": data.get("merchant_reference")
                or self.pick(payload, "merchantReference", "requestReference", "checkoutRequestId"),
                "account_reference": data.get("account_reference")
                or self.pick(payload, "customerReference", "paybillAccount", "tillNumber"),
                "phone_number": data.get("phone_number")
                or normalize_phone(self.pick(payload, "customerMobileNumber", "payerMobileNumber")),
                "status": data.get("status")
                or self.map_status(self.pick(payload, "resultCode", "statusCode")),
            }
        )
        return data
