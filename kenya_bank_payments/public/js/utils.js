frappe.provide("kenya_bank_payments");

kenya_bank_payments.get_provider_for_mode_of_payment = function (mode_of_payment) {
	if (!mode_of_payment) {
		return Promise.resolve(null);
	}

	return frappe.db
		.get_list("Kenya Bank Provider", {
			fields: ["name"],
			filters: {
				mode_of_payment,
				enabled: 1,
			},
			limit: 1,
		})
		.then((rows) => (rows && rows.length ? rows[0].name : null));
};
