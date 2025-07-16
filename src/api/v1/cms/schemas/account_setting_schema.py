from datetime import datetime, date, timezone
from typing import Optional, List

from fastapi.params import Query
from pydantic import model_validator, BaseModel, Field

from src.api.auth.schemas.auth_schemas import CurrentRole
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.enums.enums import Role


class FilterParams(BaseModel):
    from_date: Optional[date] = None
    to_date: Optional[date] = None
    belong_to: Optional[str] = None
    levels: Optional[str] = None
    is_activate: bool = False
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def check_date_pair(self):
        if (self.from_date and not self.to_date) or (self.to_date and not self.from_date):
            raise ValueError("Both 'from_date' and 'to_date' must be provided together.")
        return self


class UpdateAccount(CamelCaseModel):
    id: str
    phone: str
    name: str
    belong: str
    old_belong: str
    account_level: str
    old_account_level: str
    status: bool
    memo: Optional[str] = None


class CreateAccount(CamelCaseModel):
    phone: str
    name: str
    belong: str
    account_level: str
    memo: Optional[str] = None

class AccountInfo(CamelCaseModel):
    id: str
    phone: str
    name: str
    belong: str
    account_level: str
    memo: Optional[str] = None
    last_login: Optional[datetime] = None
    date_created: datetime
    registrant: str
    status: bool
    updatable: bool
    deletable: bool

    class Config:
        json_encoders = {
            datetime: lambda v: v.strftime('%Y-%m-%dT%H:%M:%SZ')
        }

class PermissionMapping(CamelCaseModel):
    id: str
    name: str
    roles: List[CurrentRole] = Field(default_factory=list)
