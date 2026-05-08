import frappe
from frappe import _


def get_connector(provider_name):
    provider = frappe.get_cached_doc("Kenya Bank Provider", provider_name)
    dotted_path = provider.connector_class or "kenya_bank_payments.providers.generic.GenericBankConnector"
    connector_class = frappe.get_attr(dotted_path)
    return connector_class(provider)


def get_provider_by_code(provider_code):
    name = frappe.db.get_value("Kenya Bank Provider", {"provider_code": provider_code, "enabled": 1}, "name")
    if not name:
        frappe.throw(_("Enabled bank provider {0} was not found.").format(provider_code))
    return name
