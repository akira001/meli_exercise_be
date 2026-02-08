from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from src.api.auth import auth
from src.api.auth.schemas.auth_schemas import OtpRequest, OtpVerify, RefreshRequest
from src.core.commons.message_commons import (
    OTP_SENT_SUCCESSFULLY,
    OTP_VERIFIED_SUCCESSFULLY,
    TOKEN_REFRESHED_SUCCESSFULLY,
)
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import AUTH, REFRESH, REQUEST_OTP, V1, VERIFY_OTP
from src.core.database import get_db
from src.core.enums.enums import Role

router = APIRouter(prefix=AUTH + V1, tags=["auth"])


@router.post(REQUEST_OTP)
def request_otp_agency(otp_request: OtpRequest, request: Request, db: Session = Depends(get_db)):
    auth.create_otp(
        otp_request.phone_number,
        otp_request.country_code,
        False,
        False,
        request.state.api_key,
        db,
        [Role.SUPER_ADMIN, Role.GENERAL_CONTENT_MANAGER, Role.GENERAL_SERVICE_MANAGER],
    )
    return CommonResponse(message=Message(description=OTP_SENT_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True)


@router.post(VERIFY_OTP, response_model=CommonResponse)
def verify_otp_and_login(otp_verify: OtpVerify, request: Request, db: Session = Depends(get_db)):
    token_response = auth.verify_otp_and_login(otp_verify, request.state.api_key, False, db)
    return CommonResponse(
        message=Message(description=OTP_VERIFIED_SUCCESSFULLY, code=status.HTTP_200_OK), data=token_response, success=True
    )


@router.post(REFRESH, response_model=CommonResponse)
def refresh_token(refresh_request: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    token_response = auth.refresh_token(refresh_request.refresh_token, request.state.api_key, False, db)
    return CommonResponse(
        message=Message(description=TOKEN_REFRESHED_SUCCESSFULLY, code=status.HTTP_200_OK), data=token_response, success=True
    )
