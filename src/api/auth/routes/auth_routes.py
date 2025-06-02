from fastapi import APIRouter, Depends, status, Request
from sqlalchemy.orm import Session

from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import REQUEST_OTP, VERIFY_OTP, REFRESH, AUTH, V1

from src.api.auth import auth
from src.api.auth.schemas.auth_schemas import OtpRequest, OtpVerify, RefreshRequest
from src.core.database import get_db
from src.core.constants.message_constants import OTP_SENT_SUCCESSFULLY, OTP_VERIFIED_SUCCESSFULLY, \
    TOKEN_REFRESHED_SUCCESSFULLY

router = APIRouter(prefix=AUTH+V1, tags=["auth"])

@router.post(REQUEST_OTP)
def request_otp(otp_request: OtpRequest, request: Request, db: Session = Depends(get_db)):
    auth.create_otp(otp_request.phone_number, otp_request.country_code, otp_request.is_mobile, request.state.api_key, otp_request.is_sandbox, db)
    return CommonResponse(
        message=Message(description=OTP_SENT_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=None,
        success=True
    )

@router.post(VERIFY_OTP, response_model=CommonResponse)
def verify_otp_and_login(otp_verify: OtpVerify, request: Request, db: Session = Depends(get_db)):
    token_response = auth.verify_otp_and_login(otp_verify.phone_number, otp_verify.otp, request.state.api_key, db)
    return CommonResponse(
        message=Message(description=OTP_VERIFIED_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=token_response,
        success=True
    )

@router.post(REFRESH, response_model=CommonResponse)
def refresh_token(refresh_request: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    token_response = auth.refresh_token(refresh_request.refresh_token, request.state.api_key, db)
    return CommonResponse(
        message=Message(description=TOKEN_REFRESHED_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=token_response,
        success=True
    )
