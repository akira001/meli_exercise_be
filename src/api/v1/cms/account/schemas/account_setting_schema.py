from datetime import date, datetime
from typing import List, Optional

from pydantic import Field, model_validator

from src.api.auth.schemas.auth_schemas import CurrentRole
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import PHONE_PATTERN


class FilterParams(CamelCaseModel):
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


class UpdatePermission(CamelCaseModel):
    id: str
    is_delete: bool
    is_new: bool


class UpdateAccount(CamelCaseModel):
    phone: str = Field(..., pattern=PHONE_PATTERN)
    name: str
    belong: str
    old_belong: str
    account_level: str
    old_account_level: str
    status: bool
    memo: Optional[str] = None
    permissions: Optional[List[UpdatePermission]] = None


class CreateAccount(CamelCaseModel):
    phone: str = Field(..., pattern=PHONE_PATTERN)
    name: str
    belong: str
    account_level: str
    memo: Optional[str] = None
    permissions: List[str]
    country_code: Optional[str] = None


class AccountInfo(CamelCaseModel):
    id: str
    phone: str
    name: str
    belong: str
    account_level: str
    account_level_name: str
    memo: Optional[str] = None
    last_login: Optional[datetime] = None
    date_created: datetime
    registrant: Optional[List[str]] = None
    status: bool
    updatable: bool
    deletable: bool
    permissions: Optional[List[str]] = None

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class PermissionMapping(CamelCaseModel):
    id: str
    name: str
    roles: List[CurrentRole]
