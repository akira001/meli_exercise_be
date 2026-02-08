from datetime import datetime, timezone
from typing import List, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.inquiry_management.schemas.inquiry_management_schema import (
    InquiryData,
    InquiryFilterParams,
    InquiryItem,
    InquiryReply,
)
from src.api.v1.cms.service.inquiry_management.services import get_inquiry_waiting_time
from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import (
    INQUIRY_ALREADY_READ,
    INVALID_INQUIRY_STATE,
)
from src.core.commons.response_commons import Message, PaginatedAnyResponse
from src.core.enums.enums import (
    InquirySearchType,
    InquiryState,
    InquiryStatus,
    JobType,
    Role,
)
from src.core.exception.application_exceptions import ValidationException
from src.core.models.models import InquiryModel, UserModel, UserTenantModel
from src.scheduler.tasks import send_inquiry


def get_inquiry_list(request: InquiryFilterParams, current_user: CurrentUser, db: Session) -> PaginatedAnyResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    query = (
        db.query(InquiryModel)
        .join(UserModel, InquiryModel.user_id == UserModel.id)
        .join(UserTenantModel, UserModel.id == UserTenantModel.user_id)
        .where(UserModel.id != current_user.user_id, UserTenantModel.role_id == Role.USER_PLAYER.value[0])
        .order_by(InquiryModel.created_at.desc())
    )

    if request.from_date and request.to_date:
        query = query.where(func.date(InquiryModel.created_at).between(request.from_date, request.to_date))

    if request.state:
        state_list = [st.strip().upper() for st in request.state.split(",") if st.strip()]
        valid_state = {e.name for e in InquiryState}
        if not set(state_list).issubset(valid_state):
            raise ValidationException(message=INVALID_INQUIRY_STATE)
        query = query.where(InquiryModel.state.in_(state_list))

    if request.search_type and request.search_value:
        query = _apply_inquiry_search_filters(request, query)

    total_results = query.all()
    count_pending = sum(1 for inquiry in total_results if inquiry.state == InquiryState.PENDING.name)
    count_completed = sum(1 for inquiry in total_results if inquiry.state == InquiryState.COMPLETED.name)
    total = len(total_results)

    inquiry_list_pagination = query.offset(skip).limit(size).all()

    pic_maps = get_inquiry_pic(inquiry_list_pagination, db)
    user_tuples = get_inquiry_users_info(inquiry_list_pagination, db)

    inquiry_list_final = []

    if not request.is_display_list:
        return PaginatedAnyResponse(
            message=Message(code=status.HTTP_200_OK),
            page=page,
            size=size,
            total=total,
            data=InquiryData(
                count_pending=count_pending,
                count_completed=count_completed,
                inquiries=[],
            ),
        )

    for item in inquiry_list_pagination:
        pic_name = pic_maps.get(item.pic, "") if item.pic else ""

        waiting_time = get_inquiry_waiting_time(item.created_at, item.response_at)

        inquiry_user_id = item.user_id
        user_info = next(filter(lambda user: user[0] == inquiry_user_id, user_tuples), None)
        user_name = user_info[1] if user_info else ""
        user_phone = user_info[2] if user_info else ""

        inquiry_item = InquiryItem(
            id=item.uuid,
            inquiry_number=item.inquiry_number,
            question=item.question or "",
            answer=item.answer or "",
            state=item.state,
            status=item.status or "",
            waiting_time=waiting_time,
            created_at=item.created_at,
            response_at=item.response_at,
            pic_name=pic_name,
            user_name=user_name,
            user_phone=user_phone,
            user_id=item.user_id,
            belong_id=item.tenant_id,
        )
        inquiry_list_final.append(inquiry_item)

    inquiry_data = InquiryData(
        count_pending=count_pending,
        count_completed=count_completed,
        inquiries=inquiry_list_final,
    )

    return PaginatedAnyResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=inquiry_data,
    )


def _apply_inquiry_search_filters(request: InquiryFilterParams, query):
    if request.search_type == InquirySearchType.PHONE:
        return query.where(UserModel.phone.like(f"%{request.search_value}%"))
    elif request.search_type == InquirySearchType.MEMBER_NAME:
        return query.where(UserModel.user_name.like(f"%{request.search_value}%"))
    elif request.search_type == InquirySearchType.QUESTION:
        return query.where(InquiryModel.question.like(f"%{request.search_value}%"))
    return query


def get_inquiry_users_info(inquiry_list, db: Session) -> List[Tuple[str, str, str]]:
    user_ids = list(set([item.user_id for item in inquiry_list]))
    users = db.execute(select(UserModel).where(UserModel.id.in_(user_ids))).scalars().all()
    results = []
    for item in users:
        results.append((item.id, item.user_name, item.phone))
    return results


def get_inquiry_pic(inquiry_list, db: Session) -> dict:
    pic_ids = list(set([item.pic for item in inquiry_list if item.pic]))
    pics = db.execute(select(UserModel).where(UserModel.id.in_(pic_ids))).scalars().all()
    pic_maps = {pic.id: pic.user_name for pic in pics}
    return pic_maps


def reply_inquiry(inquiry_id: str, request: InquiryReply, current_user: CurrentUser, db: Session):
    inquiry_model = db.execute(
        select(InquiryModel).where(
            InquiryModel.uuid == inquiry_id,
        )
    ).scalar_one_or_none()

    if not inquiry_model:
        return

    inquiry_state = inquiry_model.state or ""
    inquiry_status = inquiry_model.status or ""

    if inquiry_status == InquiryStatus.READ and inquiry_state == InquiryState.COMPLETED:
        raise ValidationException(INQUIRY_ALREADY_READ, ErrorCode.INQUIRY_ALREADY_READ)

    current_time = datetime.now(timezone.utc)
    inquiry_model.answer = request.answer
    inquiry_model.state = InquiryState.COMPLETED
    inquiry_model.status = InquiryStatus.UNREAD
    inquiry_model.response_at = current_time
    inquiry_model.update_at = current_time
    inquiry_model.pic = current_user.user_id

    send_inquiry(inquiry_model.user_id, inquiry_model.tenant_id, JobType.INQUIRY.value, request.answer, inquiry_id)

    db.commit()
