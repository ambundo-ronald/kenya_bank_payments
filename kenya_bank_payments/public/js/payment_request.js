frappe.ui.form.on("Payment Request", {
	mode_of_payment(frm) {
		if (frm.doc.mode_of_payment && !frm.doc.kenya_bank_provider) {
			kenya_bank_payments.get_provider_for_mode_of_payment(frm.doc.mode_of_payment).then((provider) => {
				if (provider) {
					frm.set_value("kenya_bank_provider", provider);
				}
			});
		}
	},
});
