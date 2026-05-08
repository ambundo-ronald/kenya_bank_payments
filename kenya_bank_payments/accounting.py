import erpnext
import frappe
from erpnext.accounts.doctype.journal_entry.journal_entry import get_default_bank_cash_account
from erpnext.accounts.party import get_party_account
from erpnext.accounts.utils import get_account_currency
from erpnext.setup.utils import get_exchange_rate
from frappe import _
from frappe.utils import cint, flt, nowdate


def create_collection_payment_entry(transaction, submit=1):
    if transaction.payment_entry:
        return frappe.get_doc("Payment Entry", transaction.payment_entry)
    if transaction.direction != "Incoming":
        frappe.throw(_("Only incoming transactions can be reconciled as customer collections."))
    if not transaction.customer:
        transaction.customer = find_customer(transaction)
    if not transaction.customer:
        frappe.throw(_("Customer could not be resolved for transaction {0}.").format(transaction.name))

    provider = frappe.get_cached_doc("Kenya Bank Provider", transaction.provider)
    company = transaction.company or provider.company
    mode_of_payment = transaction.mode_of_payment or provider.mode_of_payment
    if not company or not mode_of_payment:
        frappe.throw(_("Company and Mode of Payment are required for reconciliation."))

    payment_entry = _make_payment_entry(
        company=company,
        party_type="Customer",
        party=transaction.customer,
        amount=transaction.amount,
        currency=transaction.currency or "KES",
        mode_of_payment=mode_of_payment,
        reference_no=transaction.external_reference or transaction.name,
        reference_date=transaction.transaction_date or nowdate(),
        submit=cint(submit),
        references=_get_references(transaction),
    )
    transaction.db_set("payment_entry", payment_entry.name)
    transaction.db_set("status", "Reconciled")
    return payment_entry


def find_customer(transaction):
    reference = transaction.account_reference or transaction.merchant_reference or transaction.invoice_number
    if reference:
        for doctype, fieldname, filters in (
            ("Sales Invoice", "customer", {"docstatus": 1}),
            ("Sales Order", "customer", {"docstatus": 1}),
            ("Customer", "name", {}),
        ):
            row_filters = {"name": reference}
            row_filters.update(filters)
            customer = frappe.db.get_value(doctype, row_filters, fieldname)
            if customer:
                return customer
    return None


def _get_references(transaction):
    reference = transaction.account_reference or transaction.merchant_reference or transaction.invoice_number
    if not reference:
        return []

    refs = []
    for doctype in ("Sales Invoice", "Sales Order"):
        if frappe.db.exists(doctype, {"name": reference, "docstatus": 1}):
            refs.append(
                {
                    "reference_doctype": doctype,
                    "reference_name": reference,
                    "allocated_amount": flt(transaction.amount),
                }
            )
            break
    return refs


def _make_payment_entry(company, party_type, party, amount, currency, mode_of_payment, reference_no, reference_date, submit=1, references=None):
    party_account = get_party_account(party_type, party, company)
    if not party_account:
        frappe.throw(_("No party account found for {0} {1}.").format(party_type, party))

    party_account_currency = get_account_currency(party_account)
    bank = get_default_bank_cash_account(company, "Bank", mode_of_payment=mode_of_payment)
    if not bank:
        bank = get_default_bank_cash_account(company, "Cash", mode_of_payment=mode_of_payment)
    if not bank:
        frappe.throw(_("No default Bank or Cash account found for Mode of Payment {0}.").format(mode_of_payment))

    posting_date = nowdate()
    company_currency = frappe.get_cached_value("Company", company, "default_currency")
    conversion_rate = get_exchange_rate(currency, company_currency, posting_date, "for_selling")
    received_amount = flt(amount)
    paid_amount = flt(amount)
    if party_account_currency != bank.account_currency:
        received_amount = paid_amount * conversion_rate

    pe = frappe.new_doc("Payment Entry")
    pe.payment_type = "Receive"
    pe.company = company
    pe.cost_center = erpnext.get_default_cost_center(company)
    pe.posting_date = posting_date
    pe.mode_of_payment = mode_of_payment
    pe.party_type = party_type
    pe.party = party
    pe.paid_from = party_account
    pe.paid_to = bank.account
    pe.paid_from_account_currency = party_account_currency
    pe.paid_to_account_currency = bank.account_currency
    pe.paid_amount = paid_amount
    pe.received_amount = received_amount
    pe.reference_no = reference_no
    pe.reference_date = reference_date
    pe.setup_party_account_field()
    pe.set_missing_values()
    pe.set_amounts()

    for ref in references or []:
        pe.append("references", ref)

    pe.insert(ignore_permissions=True)
    if submit:
        pe.submit()
    return pe
