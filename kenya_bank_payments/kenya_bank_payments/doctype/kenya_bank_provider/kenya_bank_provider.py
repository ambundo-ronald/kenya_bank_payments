import frappe
from frappe import _
from frappe.model.document import Document


class KenyaBankProvider(Document):
    def validate(self):
        if self.enabled and not self.company:
            frappe.throw(_("Company is required when a bank provider is enabled."))
        if self.enabled and not self.mode_of_payment:
            frappe.throw(_("Mode of Payment is required when a bank provider is enabled."))
        if not self.connector_class:
            self.connector_class = "kenya_bank_payments.providers.generic.GenericBankConnector"
        if self.provider_code == "NCBA" and self.connector_class == "kenya_bank_payments.providers.generic.GenericBankConnector":
            self.connector_class = "kenya_bank_payments.providers.ncba.NCBABankConnector"
