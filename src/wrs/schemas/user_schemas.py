import datetime

from src.core.commons.camel_case_model import CamelCaseModel


class UserBasicInfoWRS(CamelCaseModel):
    userUuid: str
    gender: str
    birthyear: int
    height: float
    weight: float


class ClientUser(CamelCaseModel):
    clientKey: str
    userUuid: str
    gender: str
    birthyear: int
    height: float
    weight: float
    insertAt: datetime.datetime
