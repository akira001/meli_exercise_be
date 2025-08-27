from typing import Optional

from src.core.commons.camel_case_model import CamelCaseModel


class OtpRequest(CamelCaseModel):
    phone_number: str
    country_code: str
    is_mobile: bool = False


class OtpVerify(CamelCaseModel):
    phone_number: str
    otp: str
    app_os: Optional[str] = None
    app_version: Optional[str] = None
    app_model: Optional[str] = None
    country_code: Optional[str] = None


class TokenResponse(CamelCaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    is_has_basic_info: bool = False


class RefreshRequest(CamelCaseModel):
    refresh_token: str


class CurrentRole(CamelCaseModel):
    id: str
    name: str


class CurrentTenant(CamelCaseModel):
    id: str
    name: str


class CurrentUser(CamelCaseModel):
    user_id: str
    user_uuid: Optional[str] = None
    phone: str
    gender: Optional[str] = None
    role: CurrentRole
    tenant: CurrentTenant
