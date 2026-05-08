import json
import re

import frappe
from frappe.utils import cstr


SECRET_KEYS = {"password", "secret", "token", "authorization", "consumer_secret", "client_secret", "api_key"}


def get_request_payload():
    request = frappe.local.request
    if request.is_json:
        return request.get_json(silent=True) or {}

    data = request.get_data(as_text=True)
    if data:
        try:
            return json.loads(data)
        except ValueError:
            return {"raw": data}

    return dict(frappe.form_dict)


def normalize_phone(value):
    digits = re.sub(r"\D", "", cstr(value))
    if digits.startswith("0") and len(digits) == 10:
        return "254" + digits[1:]
    if digits.startswith("7") and len(digits) == 9:
        return "254" + digits
    return digits


def mask_secrets(value):
    if isinstance(value, dict):
        masked = {}
        for key, item in value.items():
            if key.lower() in SECRET_KEYS or any(word in key.lower() for word in SECRET_KEYS):
                masked[key] = "********"
            else:
                masked[key] = mask_secrets(item)
        return masked
    if isinstance(value, list):
        return [mask_secrets(item) for item in value]
    return value
