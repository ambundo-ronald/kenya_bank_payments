import frappe
from frappe.model.document import Document

from kenya_bank_payments.accounting import create_collection_payment_entry


class KenyaBankReconciliation(Document):
    def on_submit(self):
        tx = frappe.get_doc("Kenya Bank Transaction", self.transaction)
        pe = create_collection_payment_entry(tx, submit=self.submit_payment_entry)
        self.db_set("payment_entry", pe.name)
