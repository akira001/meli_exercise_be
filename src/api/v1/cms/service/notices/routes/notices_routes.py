from fastapi import APIRouter, Depends, Path, status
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
from src.core.constants.path_constants import ADMIN, NOTICES, STATUS, V1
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
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    notices_service.create_notices(request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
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
    notice_id: str = Path(alias="noticeId"),
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    notices_service.update_notice(notice_id, request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


#
# @router.post("/upload")
# async def upload_files(files: List[UploadFile] = File(..., description="Upload up to 10 image files")):
#     if len(files) > MAX_ATTACHMENTS:
#         raise HTTPException(status_code=400, detail=f"Too many files. Max {MAX_ATTACHMENTS} allowed.")
#
#     uploaded_urls = []
#
#     for file in files:
#         content = await file.read()
#         validate_file(file, content)
#         url = upload_to_s3(file, content)
#         uploaded_urls.append(url)
#
#     # Build HTML with embedded images (you could store just URLs in DB)
#     image_tags = [f'<img src="{url}" style="max-width:300px;" />' for url in uploaded_urls]
#     body_with_images = text + "<br>" + "<br>".join(image_tags)
#
#     return {"message": "Notice created successfully", "body_html": body_with_images, "image_urls": uploaded_urls}
