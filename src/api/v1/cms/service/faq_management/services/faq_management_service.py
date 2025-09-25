from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.faq_management.schemas.faq_management_schema import (
    CreateFaqItem,
    FaqData,
    FaqFilterParams,
    FaqItem,
    UpdateFaqPositions,
    UpdateStatusFaq,
)
from src.core.commons.error_message_commons import (
    DUPLICATE_POSITIONS,
    FAQ_NOT_FOUND,
    INVALID_FAQ_CATEGORY,
)
from src.core.commons.response_commons import Message, PaginatedAnyResponse
from src.core.enums.enums import FaqCategory, FaqSearchType
from src.core.exception.application_exceptions import (
    NotFoundException,
    ValidationException,
)
from src.core.models.models import FaqManagementModel, UserModel


def get_faqs(request: FaqFilterParams, current_user: CurrentUser, db: Session):
    page = request.page
    size = request.size
    skip = (page - 1) * size

    base_query = db.query(FaqManagementModel)

    if request.from_date and request.to_date:
        base_query = base_query.where(func.date(FaqManagementModel.updated_at).between(request.from_date, request.to_date))
    if request.status is not None:
        base_query = base_query.where(FaqManagementModel.is_displayed == request.status)
    if request.search_type and request.search_value:
        base_query = _apply_faq_search_filters(request, base_query)

    all_faqs = base_query.order_by(FaqManagementModel.position.asc()).all()
    count_display = sum(item.is_displayed for item in all_faqs)
    count_not_display = sum(not item.is_displayed for item in all_faqs)
    total = len(all_faqs)

    faq_list_pagination = all_faqs[skip : skip + size]
    pic_maps = get_faq_pic(faq_list_pagination, db)

    faqs_final = [
        FaqItem(
            id=item.uuid,
            category=item.category,
            question=item.question,
            answer=item.answer,
            position=item.position,
            status=item.is_displayed,
            updated_at=item.updated_at,
            pic_name=pic_maps.get(item.created_by) if item.created_by else "",
        )
        for item in faq_list_pagination
    ]

    result = FaqData(
        count_display=count_display,
        count_not_display=count_not_display,
        notices=faqs_final,
    )

    return PaginatedAnyResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=result,
    )


def create_faq(request: CreateFaqItem, current_user: CurrentUser, db: Session):
    validate_faq_parameter(request.category)

    current_time = datetime.now(timezone.utc)

    position = db.query(func.coalesce(func.max(FaqManagementModel.position), 0) + 1).scalar()
    db.add(
        FaqManagementModel(
            category=request.category,
            question=request.question,
            answer=request.answer,
            is_displayed=request.is_displayed,
            position=position,
            created_by=current_user.user_id,
            created_at=current_time,
            updated_at=current_time,
        )
    )
    db.commit()


def validate_faq_parameter(
    faq_category: str | None,
):
    if faq_category:
        valid_category = {e.name for e in FaqCategory}
        if faq_category.upper() not in valid_category:
            raise ValidationException(message=INVALID_FAQ_CATEGORY)


def _apply_faq_search_filters(request: FaqFilterParams, query):
    if request.search_type == FaqSearchType.QUESTION_ANSWER:
        return query.where(
            FaqManagementModel.question.like(f"%{request.search_value}%")
            | FaqManagementModel.answer.like(f"%{request.search_value}%")
        )
    elif request.search_type == FaqSearchType.PIC:
        query = query.join(UserModel, FaqManagementModel.created_by == UserModel.id)
        return query.where(UserModel.user_name.like(f"%{request.search_value}%"))
    return query


def get_faq_pic(faq_list, db: Session) -> dict:
    pic_ids = list(set([item.created_by for item in faq_list if item.created_by]))
    pics = db.execute(select(UserModel).where(UserModel.id.in_(pic_ids))).scalars().all()
    pic_maps = {pic.id: pic.user_name for pic in pics}
    return pic_maps


def update_status(faq_id: str, request: UpdateStatusFaq, current_user: CurrentUser, db: Session):
    faq_model = db.execute(select(FaqManagementModel).where(FaqManagementModel.uuid == faq_id)).scalar_one_or_none()
    if not faq_model:
        raise NotFoundException(FAQ_NOT_FOUND)

    faq_model.is_displayed = request.is_displayed
    faq_model.updated_at = datetime.now(timezone.utc)
    faq_model.updated_by = current_user.user_id
    db.commit()


def update_faq(faq_id: str, request: CreateFaqItem, current_user: CurrentUser, db: Session):
    validate_faq_parameter(request.category)

    faq_model = db.execute(select(FaqManagementModel).where(FaqManagementModel.uuid == faq_id)).scalar_one_or_none()
    if not faq_model:
        raise NotFoundException(FAQ_NOT_FOUND)

    faq_model.category = request.category
    faq_model.question = request.question
    faq_model.answer = request.answer
    faq_model.is_displayed = request.is_displayed
    faq_model.updated_at = datetime.now(timezone.utc)
    faq_model.updated_by = current_user.user_id
    db.commit()


def update_faq_positions(
    request: UpdateFaqPositions,
    current_user: CurrentUser,
    db: Session,
):
    faq_ids = [item.id for item in request.faq_positions]
    positions = [item.position for item in request.faq_positions]

    if len(positions) != len(set(positions)):
        raise ValidationException(DUPLICATE_POSITIONS)

    faqs = db.query(FaqManagementModel).filter(FaqManagementModel.uuid.in_(faq_ids)).all()

    position_map = {item.id: item.position for item in request.faq_positions}

    for faq in faqs:
        faq.position = position_map.get(faq.uuid, faq.position)

    db.commit()
