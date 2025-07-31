import datetime
from typing import Optional

from src.core.commons.camel_case_model import CamelCaseModel


class UserBasicInfoWRS(CamelCaseModel):
    userUuid: str
    gender: str
    birthyear: int
    height: float
    weight: float


class ClientUser(CamelCaseModel):
    clientKey: Optional[str] = None
    userUuid: Optional[str] = None
    gender: Optional[str] = None
    birthyear: Optional[int] = None
    height: Optional[float] = None
    weight: Optional[float] = None
    insertAt: Optional[datetime.datetime] = None
