frappe.ui.form.on("POS Invoice", {
	refresh(frm) {
		if (frm.doc.docstatus !== 0) {
			return;
		}

		frm.add_custom_button(__("Kenya Bank Collection"), () => {
			frappe.prompt(
				[
					{ fieldtype: "Link", fieldname: "provider", label: __("Provider"), options: "Kenya Bank Provider", reqd: 1 },
					{ fieldtype: "Data", fieldname: "phone_number", label: __("Phone Number") },
					{ fieldtype: "Currency", fieldname: "amount", label: __("Amount"), default: frm.doc.rounded_total || frm.doc.grand_total, reqd: 1 },
				],
				(values) => {
					frappe.call({
						method: "kenya_bank_payments.api.initiate_collection",
						args: {
							provider: values.provider,
							amount: values.amount,
							phone_number: values.phone_number,
							account_reference: frm.doc.name,
							reference_doctype: frm.doc.doctype,
							reference_name: frm.doc.name,
						},
						callback: (r) => {
							if (r.message && r.message.transaction) {
								frm.set_value("kenya_bank_transaction", r.message.transaction);
							}
						},
					});
				},
				__("Kenya Bank Collection"),
				__("Initiate")
			);
		}, __("Payments"));
	},
});
