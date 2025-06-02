from pydantic import BaseModel

class OtpRequest(BaseModel):
    phone_number: str
    country_code: str
    is_mobile: bool = False
    is_sandbox: bool = False

class OtpVerify(BaseModel):
    phone_number: str
    otp: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    is_has_basic_info: bool = False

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
    phone: str
    role: CurrentRole
    tenant: CurrentTenant
