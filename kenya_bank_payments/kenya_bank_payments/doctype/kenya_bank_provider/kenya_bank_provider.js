frappe.ui.form.on("Kenya Bank Provider", {
	refresh(frm) {
		if (!frm.is_new()) {
			frm.add_custom_button(__("Copy Callback URL"), () => {
				const token = frm.doc.callback_secret ? "&token=CALLBACK-SECRET" : "";
				const url = `${frappe.urllib.get_base_url()}/api/method/kenya_bank_payments.api.callback?provider=${encodeURIComponent(frm.doc.name)}${token}`;
				frappe.utils.copy_to_clipboard(url);
				frappe.show_alert({ message: __("Callback URL copied"), indicator: "green" });
			});
		}
	},
});
