from datetime import date, datetime
from typing import List, Optional

from pydantic import Field, model_validator

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import PHONE_PATTERN
from src.core.enums.enums import Gender, SearchType


class MemberFilterParams(CamelCaseModel):
    from_date: Optional[date] = None
    to_date: Optional[date] = None
    search_type: Optional[SearchType] = None
    search_value: Optional[str] = None
    gender: Optional[Gender] = None
    app_os: Optional[str] = None
    status: Optional[str] = None
    is_surgery: bool | None = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def check_date_pair(self):
        if (self.from_date and not self.to_date) or (self.to_date and not self.from_date):
            raise ValueError("Both 'from_date' and 'to_date' must be provided together.")
        return self


class SurgeryItem(CamelCaseModel):
    id: Optional[str] = None
    name: str
    occurrence_date: date


class MemberInfo(CamelCaseModel):
    id: str
    phone: str
    name: str
    gender: str
    date_of_birth: Optional[date] = None
    age: int
    country_code: str
    app_os: str
    app_version: str
    surgeries: List[SurgeryItem] = Field(default_factory=list)
    belong_id: str
    belong_name: str
    last_login: Optional[datetime] = None
    status: str
    join_via: str
    created_at: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class CreateMember(CamelCaseModel):
    phone: str = Field(..., pattern=PHONE_PATTERN)
    name: str
    date_of_birth: date
    belong_id: str
    gender: Gender
    country_code: str
    height: Optional[float] = None
    weight: Optional[float] = None
    status: str
    join_via: str
    surgeries: List[SurgeryItem] = Field(default_factory=list)
    message_invitation: Optional[str] = None
    is_send_invitation: bool = False


class TenantMember(CamelCaseModel):
    id: str
    name: str
