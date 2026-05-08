from frappe.model.document import Document

from kenya_bank_payments.accounting import find_customer


class KenyaBankTransaction(Document):
    def validate(self):
        if not self.currency:
            self.currency = "KES"
        if self.direction == "Incoming" and not self.customer:
            self.customer = find_customer(self)
