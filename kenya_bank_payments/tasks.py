import frappe

from kenya_bank_payments.providers.registry import get_connector


def update_pending_transactions():
    pending = frappe.get_all(
        "Kenya Bank Transaction",
        filters={"status": ["in", ["Queued", "Pending", "Submitted"]]},
        fields=["name", "provider"],
        limit=100,
    )
    for row in pending:
        try:
            get_connector(row.provider).update_status(row.name)
        except Exception:
            frappe.log_error(frappe.get_traceback(), f"Kenya Bank status update failed: {row.name}")
