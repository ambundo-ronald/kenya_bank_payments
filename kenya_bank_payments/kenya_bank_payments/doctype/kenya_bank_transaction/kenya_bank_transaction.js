frappe.ui.form.on("Kenya Bank Transaction", {
	refresh(frm) {
		if (!frm.is_new() && frm.doc.direction === "Incoming" && frm.doc.status === "Completed" && !frm.doc.payment_entry) {
			frm.add_custom_button(__("Reconcile"), () => {
				frappe.call({
					method: "kenya_bank_payments.api.reconcile_transaction",
					args: { transaction: frm.doc.name },
					callback: () => frm.reload_doc(),
				});
			});
		}
	},
});
