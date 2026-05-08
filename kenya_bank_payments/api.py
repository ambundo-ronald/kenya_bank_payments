import json

import frappe
from frappe import _

from kenya_bank_payments.accounting import create_collection_payment_entry
from kenya_bank_payments.providers.registry import get_connector
from kenya_bank_payments.utils import get_request_payload, mask_secrets


@frappe.whitelist()
def initiate_collection(provider, amount, phone_number=None, account_reference=None, reference_doctype=None, reference_name=None):
    connector = get_connector(provider)
    response = connector.initiate_collection(
        amount=amount,
        phone_number=phone_number,
        account_reference=account_reference,
        reference_doctype=reference_doctype,
        reference_name=reference_name,
    )
    return response


@frappe.whitelist()
def initiate_dynamic_qr(provider, amount, account_reference=None, reference_doctype=None, reference_name=None):
    connector = get_connector(provider)
    response = connector.initiate_dynamic_qr(
        amount=amount,
        account_reference=account_reference,
        reference_doctype=reference_doctype,
        reference_name=reference_name,
    )
    return response


@frappe.whitelist()
def initiate_disbursement(provider, amount, party_type, party, account_number=None, reference_doctype=None, reference_name=None):
    connector = get_connector(provider)
    response = connector.initiate_disbursement(
        amount=amount,
        party_type=party_type,
        party=party,
        account_number=account_number,
        reference_doctype=reference_doctype,
        reference_name=reference_name,
    )
    return response


@frappe.whitelist(allow_guest=True)
def callback(provider=None, token=None):
    provider = provider or frappe.form_dict.get("provider")
    if not provider:
        frappe.throw(_("Provider is required"), frappe.PermissionError)

    provider_doc = frappe.get_cached_doc("Kenya Bank Provider", provider)
    _validate_callback_secret(provider_doc, token or frappe.form_dict.get("token"))

    payload = get_request_payload()
    log = frappe.get_doc(
        {
            "doctype": "Kenya Bank Callback Log",
            "provider": provider_doc.name,
            "payload": json.dumps(mask_secrets(payload), indent=2, default=str),
        }
    ).insert(ignore_permissions=True)

    try:
        connector = get_connector(provider_doc.name)
        tx = connector.process_callback(payload)
        log.db_set({"processed": 1, "transaction": tx.name})
        frappe.db.commit()
        return {"status": "success", "transaction": tx.name}
    except Exception:
        log.db_set("error", frappe.get_traceback())
        frappe.log_error(frappe.get_traceback(), "Kenya Bank Callback Error")
        raise


@frappe.whitelist()
def reconcile_transaction(transaction, submit_payment_entry=1):
    tx = frappe.get_doc("Kenya Bank Transaction", transaction)
    pe = create_collection_payment_entry(tx, submit=submit_payment_entry)
    return pe.name


def _validate_callback_secret(provider_doc, token):
    secret = provider_doc.get_password("callback_secret") if provider_doc.callback_secret else None
    if not secret:
        return

    auth_header = frappe.get_request_header("Authorization") or ""
    bearer = auth_header.removeprefix("Bearer ").strip()
    if token != secret and bearer != secret:
        frappe.throw(_("Invalid callback token"), frappe.PermissionError)
