from pydantic import BaseModel

class OtpRequest(BaseModel):
    phone_number: str
    country_code: str

class OtpVerify(BaseModel):
    phone_number: str
    otp: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshRequest(BaseModel):
    refresh_token: str
