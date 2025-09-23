from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.exercise.schemas.exercise_schemas import (
    ApplyProtocol,
    BasicInformation,
    BasicInformationUpdate,
    CreateAccessLog,
    CreateDeviceToken,
    OtpVerifyWithdraw,
)
from src.api.v1.exercise.services import exercise_services
from src.core.commons.message_commons import (
    APPLY_PROTOCOL_SUCCESSFULLY,
    BASIC_INFO_SUCCESSFULLY,
    CREATE_ACCESS_LOG_SUCCESSFULLY,
    GET_BASIC_INFO_SUCCESSFULLY,
    OTP_SENT_SUCCESSFULLY,
    UPDATE_BASIC_INFO_SUCCESSFULLY,
    WITHDRAW_USER_SUCCESSFULLY,
)
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import (
    ACCESS_LOG,
    APPLY_PROTOCOL,
    BASIC_INFORMATION,
    DEVICE,
    EXERCISE,
    REQUEST_OTP,
    V1,
    VERIFY_OTP,
    WITHDRAW,
)
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1, tags=["exercise"])


@router.post(BASIC_INFORMATION, response_model=CommonResponse)
def save_basic_information(
    basic_info_request: BasicInformation,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.save_basic_information(basic_info_request, current_user, db)
    return CommonResponse(message=Message(description=BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True)


@router.put(BASIC_INFORMATION, response_model=CommonResponse)
def update_basic_information(
    basic_info_request: BasicInformationUpdate,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.update_basic_information(basic_info_request, current_user, db)
    return CommonResponse(
        message=Message(description=UPDATE_BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.get(BASIC_INFORMATION, response_model=CommonResponse)
def get_basic_information(
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(description=GET_BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=exercise_services.get_basic_information(current_user, db),
        success=True,
    )


@router.post(APPLY_PROTOCOL, response_model=CommonResponse)
def apply_protocol(
    apply_protocol_request: ApplyProtocol,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.apply_protocol(apply_protocol_request, current_user, db)
    return CommonResponse(
        message=Message(description=APPLY_PROTOCOL_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.post(ACCESS_LOG, response_model=CommonResponse)
def create_access_log(
    request: CreateAccessLog,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.create_user_access_log(request, current_user, db)
    return CommonResponse(
        message=Message(description=CREATE_ACCESS_LOG_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.post(DEVICE, response_model=CommonResponse)
def create_device_token(
    request: CreateDeviceToken,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.create_device_token(request, current_user, db)
    return CommonResponse(message=Message(code=status.HTTP_200_OK), data=None, success=True)


@router.post(WITHDRAW + REQUEST_OTP, response_model=CommonResponse)
def request_otp_withdraw(
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.request_otp_withdraw(current_user, db)
    return CommonResponse(message=Message(description=OTP_SENT_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True)


@router.post(WITHDRAW + VERIFY_OTP, response_model=CommonResponse)
def verify_otp_withdraw(
    request: OtpVerifyWithdraw,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.verify_otp_and_withdraw(request, current_user, db)
    return CommonResponse(
        message=Message(description=WITHDRAW_USER_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )
