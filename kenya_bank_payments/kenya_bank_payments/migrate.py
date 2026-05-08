import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


MODULE = "Kenya Bank Payments"


def is_app_installed(app_name: str) -> bool:
    return app_name in frappe.get_installed_apps()


def after_migrate():
    if is_app_installed("erpnext"):
        create_erpnext_custom_fields()


def create_erpnext_custom_fields():
    custom_fields = {
        "Payment Request": [
            {
                "fieldname": "kenya_bank_provider",
                "label": "Kenya Bank Provider",
                "fieldtype": "Link",
                "options": "Kenya Bank Provider",
                "insert_after": "mode_of_payment",
            },
            {
                "fieldname": "kenya_bank_payment_token",
                "label": "Kenya Bank Payment Token",
                "fieldtype": "Long Text",
                "insert_after": "kenya_bank_provider",
                "hidden": 1,
            },
        ],
        "Sales Invoice Payment": [
            {
                "fieldname": "kenya_bank_phone_number",
                "label": "Kenya Bank Phone Number",
                "fieldtype": "Data",
                "insert_after": "amount",
                "depends_on": 'eval: doc.type === "Phone"',
                "read_only_depends_on": 'eval: doc.type !== "Phone"',
                "in_list_view": 1,
            },
            {
                "fieldname": "kenya_bank_transaction",
                "label": "Kenya Bank Transaction",
                "fieldtype": "Link",
                "options": "Kenya Bank Transaction",
                "insert_after": "kenya_bank_phone_number",
                "read_only": 1,
                "in_list_view": 1,
            },
        ],
        "POS Invoice": [
            {
                "fieldname": "kenya_bank_transaction",
                "label": "Kenya Bank Transaction",
                "fieldtype": "Link",
                "options": "Kenya Bank Transaction",
                "insert_after": "payments",
                "read_only": 1,
            },
        ],
        "Payment Entry Reference": [
            {
                "fieldname": "kenya_bank_transaction",
                "label": "Kenya Bank Transaction",
                "fieldtype": "Link",
                "options": "Kenya Bank Transaction",
                "insert_after": "payment_request_outstanding",
                "read_only": 1,
            }
        ],
        "Bank": [
            {
                "fieldname": "kenya_bank_code",
                "label": "Kenya Bank Code",
                "fieldtype": "Data",
                "insert_after": "swift_number",
            }
        ],
    }
    create_fields(custom_fields)


def create_fields(custom_fields):
    for fields in custom_fields.values():
        for field in fields:
            field.setdefault("module", MODULE)

    create_custom_fields(custom_fields)
