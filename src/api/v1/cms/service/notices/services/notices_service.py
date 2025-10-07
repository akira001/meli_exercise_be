import uuid as uuid_pkg
from datetime import datetime, timezone

from bs4 import BeautifulSoup
from fastapi import BackgroundTasks
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.notices.schemas.notices_schema import (
    CreateNotice,
    NoticeData,
    NoticeFilterParams,
    NoticeItem,
    UpdateNotice,
    UpdateStatusNotice,
)
from src.api.v1.more.schemas.notification_schema import RepresentativeImage
from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import (
    INVALID_CONTENT_TYPE,
    INVALID_NOTICE_STATUS,
    INVALID_NOTICE_TYPE,
    NOTICE_NOT_FOUND,
    START_TIME_BEFORE_END_TIME,
    TOO_MANY_FILE,
)
from src.core.commons.response_commons import Message, PaginatedAnyResponse
from src.core.configs import settings
from src.core.configuration.s3_configuration import S3Configuration, s3_config
from src.core.enums.enums import (
    ContentType,
    NoticeDisplayStatus,
    NoticeSearchType,
    NoticeType,
)
from src.core.exception.application_exceptions import (
    NotFoundException,
    ValidationException,
)
from src.core.models.models import (
    NoticeImage,
    NoticeModel,
    UserModel,
    UserNotificationModel,
)
from src.core.utils.function_utils import is_base64_image, validate_file
from src.scheduler import tasks
from src.scheduler.config_scheduler import scheduler


def get_notices(request: NoticeFilterParams, current_user: CurrentUser, db: Session) -> PaginatedAnyResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    query = db.query(NoticeModel).order_by(NoticeModel.created_at.desc())

    if request.from_date and request.to_date:
        query = query.where(func.date(NoticeModel.created_at).between(request.from_date, request.to_date))

    if request.status:
        status_list = [st.strip().upper() for st in request.status.split(",") if st.strip()]
        valid_status = {e.name for e in NoticeDisplayStatus}
        if not set(status_list).issubset(valid_status):
            raise ValidationException(message=INVALID_NOTICE_STATUS)
        query = query.where(NoticeModel.status.in_(status_list))

    if request.search_type and request.search_value:
        query = _apply_notice_search_filters(request, query)

    total_results = query.all()
    count_pending = sum(1 for notice in total_results if notice.status == NoticeDisplayStatus.PENDING.name)
    count_display = sum(1 for notice in total_results if notice.status == NoticeDisplayStatus.DISPLAY.name)
    count_not_display = sum(1 for notice in total_results if notice.status == NoticeDisplayStatus.NOT_DISPLAY.name)
    total = len(total_results)

    notice_list_pagination = query.offset(skip).limit(size).all()
    pic_maps = get_notice_pic(notice_list_pagination, db)

    notices_final = []
    for notice in notice_list_pagination:

        notice_image = db.execute(
            select(NoticeImage.uuid, NoticeImage.url, NoticeImage.file_name, NoticeImage.file_size).where(
                NoticeImage.notice == notice.uuid, NoticeImage.is_representative_image.is_(True)
            )
        ).first()

        representative_image = None
        if notice_image:
            representative_image = RepresentativeImage(
                url=notice_image.url or "",
                size=notice_image.file_size or 0,
                name=notice_image.file_name or "",
            )

        pic_name = pic_maps.get(notice.created_by) if notice.created_by else ""
        notices_final.append(
            NoticeItem(
                id=notice.uuid,
                notice_type=notice.type.upper() if notice.type else "",
                posting_start_at=notice.posting_start_at or None,
                posting_end_at=notice.posting_end_at or None,
                title=notice.title or "",
                content=notice.content or "",
                content_type=notice.content_type.upper() if notice.content_type else "",
                pic=pic_name,
                is_pushed=notice.is_pushed,
                is_displayed=notice.is_displayed,
                is_publish_representative_image=notice.is_publish_representative_image,
                representative_image=representative_image,
                status=notice.status.upper(),
                created_at=notice.created_at,
            )
        )

    result = NoticeData(
        count_pending=count_pending,
        count_display=count_display,
        count_not_display=count_not_display,
        notices=notices_final,
    )

    return PaginatedAnyResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=result,
    )


def create_notices(request: CreateNotice, background_tasks: BackgroundTasks, current_user: CurrentUser, db: Session):
    validate_notice_parameter(
        request.posting_start_at, request.posting_end_at, request.notice_type, request.content_type, request.status
    )

    uuid = str(uuid_pkg.uuid4())
    current_time = datetime.now(timezone.utc)
    notice = NoticeModel(
        uuid=uuid,
        type=request.notice_type.upper(),
        title=request.title,
        content_type=request.content_type.upper(),
        posting_start_at=request.posting_start_at,
        posting_end_at=request.posting_end_at,
        status=request.status.upper(),
        is_displayed=request.is_displayed,
        is_pushed=request.is_pushed,
        created_by=current_user.user_id,
        created_at=current_time,
        updated_at=current_time,
        is_publish_representative_image=request.is_publish_representative_image,
    )
    content = process_html_images(notice.uuid, "", request.content, background_tasks, db)
    notice.content = content

    db.add(notice)

    db.commit()

    if request.posting_start_at and notice.is_pushed:
        scheduler.update_job_schedule(uuid, request.posting_start_at, [notice])

    return uuid


def _apply_notice_search_filters(request: NoticeFilterParams, query):
    if request.search_type == NoticeSearchType.TITLE:
        return query.where(NoticeModel.title.like(f"%{request.search_value}%"))
    elif request.search_type == NoticeSearchType.TITLE_CONTENT:
        return query.where(
            NoticeModel.title.like(f"%{request.search_value}%") | NoticeModel.content.like(f"%{request.search_value}%")
        )
    elif request.search_type == NoticeSearchType.PIC:
        query = query.join(UserModel, NoticeModel.created_by == UserModel.id)
        return query.where(UserModel.user_name.like(f"%{request.search_value}%"))
    return query


def get_notice_pic(notice_list, db: Session) -> dict:
    pic_ids = list(set([item.created_by for item in notice_list if item.created_by]))
    pics = db.execute(select(UserModel).where(UserModel.id.in_(pic_ids))).scalars().all()
    pic_maps = {pic.id: pic.user_name for pic in pics}
    return pic_maps


def update_notice(
    notice_id: str, request: UpdateNotice, background_tasks: BackgroundTasks, current_user: CurrentUser, db: Session
):
    validate_notice_parameter(
        request.posting_start_at, request.posting_end_at, request.notice_type, request.content_type, request.status
    )

    notice_model = db.execute(select(NoticeModel).where(NoticeModel.uuid == notice_id)).scalar_one_or_none()

    if not notice_model:
        raise NotFoundException(NOTICE_NOT_FOUND)

    old_posting_start_at = notice_model.posting_start_at

    current_time = datetime.now(timezone.utc)
    notice_model.type = request.notice_type.upper()
    notice_model.posting_start_at = request.posting_start_at
    notice_model.posting_end_at = request.posting_end_at
    notice_model.is_pushed = request.is_pushed
    notice_model.is_publish_representative_image = request.is_publish_representative_image
    notice_model.status = request.status.upper()
    notice_model.title = request.title
    notice_model.content_type = request.content_type.upper()
    notice_model.is_displayed = request.is_displayed
    notice_model.updated_at = current_time
    notice_model.updated_by = current_user.user_id

    content = process_html_images(notice_id, notice_model.content, request.content, background_tasks, db)
    notice_model.content = content

    if request.is_delete_representative_image:
        delete_image_representative(notice_id, db)

    if request.is_resend_now:
        tasks.send_job_now(notice_model, db)
    elif old_posting_start_at != request.posting_start_at.replace(tzinfo=None) and notice_model.is_pushed:
        db.execute(delete(UserNotificationModel).where(UserNotificationModel.notice_uuid == notice_id))
        scheduler.update_job_schedule(notice_id, request.posting_start_at, [notice_model])
    db.commit()


def validate_notice_parameter(
    start_at: datetime | None,
    end_at: datetime | None,
    notice_type: str | None,
    content_type: str | None,
    notice_status: str | None,
):
    if start_at and end_at and start_at > end_at:
        raise ValidationException(message=START_TIME_BEFORE_END_TIME)

    if notice_type:
        valid_types = {e.name for e in NoticeType}
        if notice_type.upper() not in valid_types:
            raise ValidationException(message=INVALID_NOTICE_TYPE)

    if content_type:
        valid_contents = {e.name for e in ContentType}
        if content_type.upper() not in valid_contents:
            raise ValidationException(message=INVALID_CONTENT_TYPE)

    if notice_status:
        valid_status = {e.name for e in NoticeDisplayStatus}
        if notice_status.upper() not in valid_status:
            raise ValidationException(message=INVALID_NOTICE_STATUS)


def update_status(notice_id: str, request: UpdateStatusNotice, current_user: CurrentUser, db: Session):
    if request.status:
        valid_status = {e.name for e in [NoticeDisplayStatus.DISPLAY, NoticeDisplayStatus.NOT_DISPLAY]}
        if request.status.upper() not in valid_status:
            raise ValidationException(message=INVALID_NOTICE_STATUS)

    notice_model = db.execute(select(NoticeModel).where(NoticeModel.uuid == notice_id)).scalar_one_or_none()

    if not notice_model:
        raise NotFoundException(NOTICE_NOT_FOUND)

    notice_model.status = request.status.upper()
    notice_model.is_displayed = request.status.upper() == NoticeDisplayStatus.DISPLAY.name
    notice_model.updated_at = datetime.now(timezone.utc)
    notice_model.updated_by = current_user.user_id
    db.commit()


async def upload_notice_image_representative(notice_id: str, file, background_tasks: BackgroundTasks, db: Session):
    notice_image = db.execute(
        select(NoticeImage.uuid, NoticeImage.url).where(
            NoticeImage.notice == notice_id, NoticeImage.is_representative_image.is_(True)
        )
    ).first()

    if notice_image:
        s3_config.delete_from_s3(S3Configuration.build_key(notice_image.uuid, notice_image.url))
        db.execute(delete(NoticeImage).where(NoticeImage.uuid == notice_image.uuid))

    content = await file.read()
    file_size = validate_file(file, content)
    uuid, url = s3_config.upload_to_s3(file, background_tasks, content)
    db.add(
        NoticeImage(
            uuid=uuid,
            notice=notice_id,
            file_name=file.filename,
            file_size=file_size,
            is_representative_image=True,
            url=url,
        )
    )
    db.commit()


def process_html_images(notice_uuid: str, original_html: str, html: str, background_tasks: BackgroundTasks, db: Session):
    """
    Compare prev vs new HTML and return:
      - final updated HTML
      - deleted images list [{uuid, src}]
    """
    prev_soup = BeautifulSoup(original_html, "html.parser")
    new_soup = BeautifulSoup(html, "html.parser")

    # collect old
    prev_imgs = {img.get("data-uuid"): img.get("src") for img in prev_soup.find_all("img") if img.get("data-uuid")}

    # new imgs
    new_imgs = {img.get("data-uuid"): img.get("src") for img in new_soup.find_all("img") if img.get("data-uuid")}

    # detect deleted
    deleted_imgs = [{"uuid": uuid, "src": prev_imgs[uuid]} for uuid in prev_imgs if uuid not in new_imgs]

    if (
        len(prev_imgs)
        - len(deleted_imgs)
        + sum(1 for img in new_soup.find_all("img") if img.get("src") and is_base64_image(img.get("src")))
        > settings.MAX_ATTACHMENTS
    ):
        raise ValidationException(
            message=TOO_MANY_FILE.format(MAX_ATTACHMENTS=settings.MAX_ATTACHMENTS), error_code=ErrorCode.VALIDATION_FAILED
        )

    for di in deleted_imgs:
        s3_config.delete_from_s3_by_file_url(di["src"])
        db.execute(delete(NoticeImage).where(NoticeImage.uuid == di["uuid"]))

    # process new imgs (base64 → S3)
    notice_images = []
    for img in new_soup.find_all("img"):
        uuid = img.get("data-uuid")
        src = img.get("src")

        # unchanged → skip
        if uuid and uuid in prev_imgs:
            continue

        # new base64 → upload + assign uuid
        if not uuid and is_base64_image(src):
            uuid, url = s3_config.upload_base64_and_convert_image_to_s3(src, background_tasks)
            img["src"] = url
            img["data-uuid"] = uuid
            notice_images.append(
                NoticeImage(
                    uuid=uuid,
                    notice=notice_uuid,
                    url=url,
                )
            )

    db.add_all(notice_images)
    return str(new_soup)


def delete_image_representative(notice_id: str, db: Session):
    notice_image = db.execute(
        select(NoticeImage.uuid, NoticeImage.url).where(
            NoticeImage.notice == notice_id, NoticeImage.is_representative_image.is_(True)
        )
    ).first()

    if notice_image:
        s3_config.delete_from_s3(S3Configuration.build_key(notice_image.uuid, notice_image.url))
        db.execute(delete(NoticeImage).where(NoticeImage.uuid == notice_image.uuid))
