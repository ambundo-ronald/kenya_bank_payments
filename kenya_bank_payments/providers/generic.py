from kenya_bank_payments.providers.base import BaseBankConnector


class GenericBankConnector(BaseBankConnector):
    provider_code = "GENERIC"
