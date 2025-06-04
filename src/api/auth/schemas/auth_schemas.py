from typing import Optional

from pydantic import BaseModel

class OtpRequest(BaseModel):
    phone_number: str
    country_code: str
    is_mobile: bool = False

class OtpVerify(BaseModel):
    phone_number: str
    otp: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    is_has_basic_info: bool = False
    wrs_access_token: str

class RefreshRequest(BaseModel):
    refresh_token: str

class CurrentRole(BaseModel):
    id: str
    name: str

class CurrentTenant(BaseModel):
    id: str
    name: str

class CurrentUser(BaseModel):
    user_id: str
    user_uuid: Optional[str] = None
    phone: str
    gender: Optional[str] = None
    role: CurrentRole
    tenant: CurrentTenant
