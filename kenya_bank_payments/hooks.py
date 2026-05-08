app_name = "kenya_bank_payments"
app_title = "Kenya Bank Payments"
app_publisher = "Frappe Kenya Bank"
app_description = "Provider-neutral Kenyan bank payments app for ERPNext"
app_email = "support@example.com"
app_license = "agpl-3.0"
required_apps = ["erpnext"]

fixtures = [
    {
        "doctype": "Custom Field",
        "filters": [
            ["is_system_generated", "=", 0],
            ["module", "=", "Kenya Bank Payments"],
        ],
    },
]

app_include_js = "/assets/kenya_bank_payments/js/utils.js"

doctype_js = {
    "Sales Invoice": "public/js/sales_invoice.js",
    "POS Invoice": "public/js/pos_invoice.js",
    "Payment Request": "public/js/payment_request.js",
}

scheduler_events = {
    "cron": {
        "*/15 * * * *": [
            "kenya_bank_payments.tasks.update_pending_transactions",
        ]
    }
}

after_migrate = "kenya_bank_payments.kenya_bank_payments.migrate.after_migrate"
