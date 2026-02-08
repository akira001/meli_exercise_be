from datetime import date, datetime
from typing import List, Optional

from pydantic import field_validator

from src.api.v1.exercise.schemas import date_parser
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.enums.enums import Gender


class TreatmentBasicInfo(CamelCaseModel):
    id: Optional[str] = None
    name: str
    occurrence_date: Optional[date] = None
    protocol_status: Optional[str] = None

    @field_validator("occurrence_date", mode="before")
    def validate_date(cls, value):
        return date_parser(value)


class BasicInformation(CamelCaseModel):
    name: str
    date_of_birth: date
    gender: Gender
    height: float
    weight: float
    treatments: Optional[List[TreatmentBasicInfo]] = None
    is_changed: bool = False

    @field_validator("date_of_birth", mode="before")
    def validate_date(cls, value):
        return date_parser(value)


class BasicInformationUpdate(CamelCaseModel):
    name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    height: Optional[float] = None
    weight: Optional[float] = None

    treatments: Optional[List[TreatmentBasicInfo]] = None
    is_changed: bool = False

    @field_validator("date_of_birth", mode="before")
    def validate_date(cls, value):
        if value is None:
            return None
        return date_parser(value)


class UserInfo(CamelCaseModel):
    phone_number: str = ""
    join_via: str = ""
    name: str = ""
    date_of_birth: Optional[date] = None
    gender: str = ""
    height: float = 0.0
    weight: float = 0.0
    treatments: Optional[List[TreatmentBasicInfo]] = None
    is_changed: bool = False


class ApplyProtocol(CamelCaseModel):
    treatment_id: str
    occurrence_date: date


class CreateAccessLog(CamelCaseModel):
    start_at: datetime
    end_at: datetime
    app_os: Optional[str] = None
    app_version: Optional[str] = None
    app_model: Optional[str] = None
    country_code: Optional[str] = None


class CreateDeviceToken(CamelCaseModel):
    device_token: str


class OtpVerifyWithdraw(CamelCaseModel):
    otp: str
