from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from src.api.auth import auth
from src.api.auth.schemas.auth_schemas import OtpRequest
from src.core.commons.message_commons import OTP_SENT_SUCCESSFULLY
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import AUTH, REQUEST_OTP, V1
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
