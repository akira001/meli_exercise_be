import datetime

from pydantic import BaseModel

class UserBasicInfoWRS(BaseModel):
    userUuid: str
    gender: str
    birthyear: int
    height: float
    weight: float

class ClientUser(BaseModel):
    clientKey: str
    userUuid: str
    gender: str
    birthyear: int
    height: float
    weight: float
    insertAt: datetime.datetime