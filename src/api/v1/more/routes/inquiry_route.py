from datetime import date

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.more.schemas.inquiry_schema import CreateInquiry, UpdateStatusInquiry
from src.api.v1.more.services import inquiry_service
from src.core.commons.message_commons import (
    SUBMIT_INQUIRY_SUCCESSFULLY,
    UPDATE_INQUIRY_STATUS_SUCCESSFULLY,
)
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, INQUIRY, MORE, V1
from src.core.constants.path_variable_constants import INQUIRY_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + MORE + INQUIRY, tags=["more"])


@router.get("", response_model=CommonResponse)
def get_inquiry_list(
    start_date: date = Query(alias="startDate"),
    end_date: date = Query(alias="endDate"),
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=inquiry_service.get_inquiry_list(start_date, end_date, current_user, db),
        success=True,
    )


@router.post("", response_model=CommonResponse)
def submit_inquiry(
    request: CreateInquiry,
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    inquiry_service.submit_inquiry(request, current_user, db)
    return CommonResponse(
        message=Message(description=SUBMIT_INQUIRY_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.put(INQUIRY_ID, response_model=CommonResponse)
def update_status(
    request: UpdateStatusInquiry,
    inquiry_id: str = Path(alias="inquiryId"),
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    inquiry_service.update_status(inquiry_id, request, current_user, db)
    return CommonResponse(
        message=Message(description=UPDATE_INQUIRY_STATUS_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.get(INQUIRY_ID, response_model=CommonResponse)
def get_inquiry_detail(
    inquiry_id: str = Path(alias="inquiryId"),
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=inquiry_service.get_inquiry_detail(inquiry_id, current_user, db),
        success=True,
    )
