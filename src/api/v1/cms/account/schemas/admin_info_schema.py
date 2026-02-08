from datetime import datetime

from src.core.commons.camel_case_model import CamelCaseModel


class AdminInfo(CamelCaseModel):
    phone_number: str
    name: str
    memo: str
    created_at: datetime
