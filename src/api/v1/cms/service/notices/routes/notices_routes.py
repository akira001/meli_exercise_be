from fastapi import APIRouter, BackgroundTasks, Depends, File, Path, UploadFile, status
from sqlalchemy.orm import Session

from src.api.v1.cms.service.notices.schemas.notices_schema import (
    CreateNotice,
    NoticeFilterParams,
    UpdateNotice,
    UpdateStatusNotice,
)
from src.api.v1.cms.service.notices.services import notices_service
from src.core.commons.response_commons import (
    CommonResponse,
    Message,
    PaginatedAnyResponse,
)
from src.core.constants.path_constants import (
    ADMIN,
    NOTICES,
    STATUS,
    UPLOAD_IMAGE_REPRESENTATIVE,
    V1,
)
from src.core.constants.path_variable_constants import NOTICE_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + NOTICES, tags=["notices"])


@router.get("", response_model=PaginatedAnyResponse)
def get_notices(
    request: NoticeFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return notices_service.get_notices(request, current_user, db)


@router.post("", response_model=CommonResponse)
def create_notices(
    request: CreateNotice,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    uuid_new = notices_service.create_notices(request, background_tasks, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=uuid_new,
        success=True,
    )


@router.put(NOTICE_ID + STATUS, response_model=CommonResponse)
def update_status(
    request: UpdateStatusNotice,
    notice_id: str = Path(alias="noticeId"),
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    notices_service.update_status(notice_id, request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.put(NOTICE_ID, response_model=CommonResponse)
def update_notice(
    request: UpdateNotice,
    background_tasks: BackgroundTasks,
    notice_id: str = Path(alias="noticeId"),
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    notices_service.update_notice(notice_id, request, background_tasks, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.post(NOTICE_ID + UPLOAD_IMAGE_REPRESENTATIVE)
async def upload_notice_image_representative(
    background_tasks: BackgroundTasks,
    notice_id: str = Path(alias="noticeId"),
    file: UploadFile = File(..., description="Upload representative image"),
    db: Session = Depends(get_db),
):

    await notices_service.upload_notice_image_representative(notice_id, file, background_tasks, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=file.filename,
        success=True,
    )
