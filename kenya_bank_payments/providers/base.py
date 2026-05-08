import json
from urllib.parse import urljoin

import frappe
from frappe import _
from frappe.integrations.utils import make_get_request, make_post_request
from frappe.utils import add_to_date, flt, now_datetime, nowdate

from kenya_bank_payments.utils import mask_secrets, normalize_phone


class BaseBankConnector:
    provider_code = "GENERIC"

    def __init__(self, provider):
        self.provider = provider

    def initiate_collection(self, amount, phone_number=None, account_reference=None, reference_doctype=None, reference_name=None):
        tx = self._new_transaction(
            direction="Incoming",
            transaction_type="Collection Request",
            amount=amount,
            phone_number=phone_number,
            account_reference=account_reference,
            reference_doctype=reference_doctype,
            reference_name=reference_name,
            status="Queued",
        )
        payload = self.build_collection_payload(tx)
        tx.db_set("raw_request", json.dumps(mask_secrets(payload), indent=2, default=str))
        response = self.post(self.provider.collection_request_path, payload)
        self.apply_initiation_response(tx, response)
        return {"transaction": tx.name, "response": mask_secrets(response)}

    def initiate_disbursement(self, amount, party_type, party, account_number=None, reference_doctype=None, reference_name=None):
        tx = self._new_transaction(
            direction="Outgoing",
            transaction_type="Disbursement",
            amount=amount,
            party_type=party_type,
            party=party,
            account_number=account_number,
            reference_doctype=reference_doctype,
            reference_name=reference_name,
            status="Queued",
        )
        payload = self.build_disbursement_payload(tx)
        tx.db_set("raw_request", json.dumps(mask_secrets(payload), indent=2, default=str))
        response = self.post(self.provider.disbursement_request_path, payload)
        self.apply_initiation_response(tx, response)
        return {"transaction": tx.name, "response": mask_secrets(response)}

    def initiate_dynamic_qr(self, amount, account_reference=None, reference_doctype=None, reference_name=None):
        tx = self._new_transaction(
            direction="Incoming",
            transaction_type="Dynamic QR",
            amount=amount,
            account_reference=account_reference,
            reference_doctype=reference_doctype,
            reference_name=reference_name,
            status="Queued",
        )
        payload = self.build_dynamic_qr_payload(tx)
        tx.db_set("raw_request", json.dumps(mask_secrets(payload), indent=2, default=str))
        response = self.post(self.provider.dynamic_qr_path, payload)
        self.apply_initiation_response(tx, response)
        return {"transaction": tx.name, "response": mask_secrets(response)}

    def process_callback(self, payload):
        data = self.normalize_callback(payload)
        tx = self.find_or_create_transaction(data)
        tx.callback_payload = json.dumps(mask_secrets(payload), indent=2, default=str)
        tx.save(ignore_permissions=True)
        self.auto_reconcile(tx)
        return tx

    def normalize_callback(self, payload):
        return {
            "external_reference": self.pick(payload, "transaction_id", "TransID", "transid", "receipt_number", "ReceiptNumber"),
            "merchant_reference": self.pick(payload, "merchant_reference", "MerchantRequestID", "CheckoutRequestID", "reference"),
            "account_reference": self.pick(payload, "account_reference", "BillRefNumber", "bill_ref_number", "accountNumber"),
            "invoice_number": self.pick(payload, "invoice_number", "InvoiceNumber"),
            "amount": flt(self.pick(payload, "amount", "TransAmount", "transaction_amount", "Amount")),
            "phone_number": normalize_phone(self.pick(payload, "phone_number", "MSISDN", "msisdn", "customer_msisdn")),
            "full_name": self.pick(payload, "full_name", "FirstName", "customer_name", "payer_name"),
            "status": self.map_status(self.pick(payload, "status", "ResultCode", "response_code", "transaction_status")),
            "raw_status": self.pick(payload, "status", "ResultDesc", "response_description", "transaction_status"),
        }

    def find_or_create_transaction(self, data):
        external_reference = data.get("external_reference")
        name = None
        if external_reference:
            name = frappe.db.exists("Kenya Bank Transaction", {"external_reference": external_reference, "provider": self.provider.name})

        tx = frappe.get_doc("Kenya Bank Transaction", name) if name else self._new_transaction(
            direction="Incoming",
            transaction_type="Collection",
            amount=data.get("amount"),
            status=data.get("status") or "Completed",
        )
        for key, value in data.items():
            if value not in (None, "") and tx.meta.has_field(key):
                setattr(tx, key, value)
        if tx.payment_entry:
            tx.status = "Reconciled"
        return tx

    def update_status(self, transaction_name):
        tx = frappe.get_doc("Kenya Bank Transaction", transaction_name)
        if not self.provider.status_query_path or not tx.external_reference:
            return tx
        response = self.get(self.provider.status_query_path.format(transaction=tx.external_reference, name=tx.name))
        data = self.normalize_callback(response)
        if data.get("status"):
            tx.status = data["status"]
        tx.raw_response = json.dumps(mask_secrets(response), indent=2, default=str)
        tx.save(ignore_permissions=True)
        self.auto_reconcile(tx)
        return tx

    def auto_reconcile(self, tx):
        if tx.direction == "Incoming" and tx.status == "Completed" and self.provider.auto_reconcile_collections and not tx.payment_entry:
            from kenya_bank_payments.accounting import create_collection_payment_entry

            create_collection_payment_entry(tx, submit=self.provider.submit_payment_entries)

    def build_collection_payload(self, tx):
        return {
            "amount": tx.amount,
            "phone_number": tx.phone_number,
            "account_reference": tx.account_reference or tx.name,
            "callback_url": self.provider.callback_url,
            "transaction_reference": tx.name,
        }

    def build_disbursement_payload(self, tx):
        return {
            "amount": tx.amount,
            "account_number": tx.account_number,
            "reference": tx.name,
            "callback_url": self.provider.callback_url,
        }

    def build_dynamic_qr_payload(self, tx):
        return {
            "amount": tx.amount,
            "account_reference": tx.account_reference or tx.name,
            "callback_url": self.provider.callback_url,
            "transaction_reference": tx.name,
        }

    def apply_initiation_response(self, tx, response):
        tx.raw_response = json.dumps(mask_secrets(response), indent=2, default=str)
        tx.status = self.map_status(self.pick(response, "status", "responseCode", "ResponseCode", "ResultCode")) or "Submitted"
        tx.external_reference = self.pick(response, "transaction_id", "TransactionID", "requestId", "conversationId") or tx.external_reference
        tx.merchant_reference = self.pick(response, "merchant_reference", "MerchantRequestID", "CheckoutRequestID") or tx.merchant_reference
        tx.save(ignore_permissions=True)

    def post(self, path, payload):
        return make_post_request(self.url(path), data=json.dumps(payload), headers=self.headers())

    def get(self, path):
        return make_get_request(self.url(path), headers=self.headers())

    def headers(self):
        headers = {"Content-Type": "application/json"}
        token = self.get_access_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if self.provider.api_key:
            headers["x-api-key"] = self.provider.get_password("api_key")
        return headers

    def get_access_token(self):
        if not self.provider.token_url:
            return None
        if self.provider.access_token and self.provider.token_expiry and self.provider.token_expiry > now_datetime():
            return self.provider.access_token

        payload = {
            "grant_type": "client_credentials",
            "client_id": self.provider.client_id,
            "client_secret": self.provider.get_password("client_secret"),
        }
        response = make_post_request(self.url(self.provider.token_url), data=payload)
        token = response.get("access_token") or response.get("token")
        if not token:
            frappe.throw(_("Bank access token response did not include a token."))

        expires_in = int(response.get("expires_in") or 3300)
        self.provider.db_set(
            {
                "access_token": token,
                "token_expiry": add_to_date(now_datetime(), seconds=expires_in - 60),
            }
        )
        return token

    def url(self, path):
        if not path:
            frappe.throw(_("Endpoint path is not configured for provider {0}.").format(self.provider.name))
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return urljoin((self.provider.base_url or "").rstrip("/") + "/", path.lstrip("/"))

    def _new_transaction(self, **values):
        doc = frappe.get_doc(
            {
                "doctype": "Kenya Bank Transaction",
                "provider": self.provider.name,
                "company": self.provider.company,
                "mode_of_payment": self.provider.mode_of_payment,
                "currency": self.provider.currency or "KES",
                "transaction_date": nowdate(),
            }
        )
        doc.update(values)
        doc.insert(ignore_permissions=True)
        return doc

    @staticmethod
    def pick(payload, *keys):
        if not isinstance(payload, dict):
            return None
        for key in keys:
            if key in payload and payload[key] not in (None, ""):
                return payload[key]
        for value in payload.values():
            if isinstance(value, dict):
                found = BaseBankConnector.pick(value, *keys)
                if found not in (None, ""):
                    return found
            elif isinstance(value, list):
                for item in value:
                    found = BaseBankConnector.pick(item, *keys)
                    if found not in (None, ""):
                        return found
        return None

    @staticmethod
    def map_status(value):
        if value in (0, "0", "00", "000", "SUCCESS", "Success", "Completed", "COMPLETED"):
            return "Completed"
        if value in ("Pending", "PENDING", "Submitted", "Queued", "Accepted"):
            return "Pending"
        if value in ("Reconciled",):
            return "Reconciled"
        if value is None:
            return None
        return "Failed"
