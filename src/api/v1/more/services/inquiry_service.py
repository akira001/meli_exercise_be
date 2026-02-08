from datetime import date, datetime, timedelta, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.more.schemas.inquiry_schema import (
    CreateInquiry,
    InquiryDetail,
    UpdateStatusInquiry,
)
from src.core.commons.error_message_commons import INVALID_INQUIRY_STAUS
from src.core.enums.enums import InquiryState, InquiryStatus
from src.core.exception.application_exceptions import ValidationException
from src.core.models.models import InquiryModel


def get_inquiry_list(start_date: date, end_date: date, current_user: CurrentUser, db: Session) -> List[InquiryDetail]:
    user_id = current_user.user_id
    tenant_id = current_user.tenant.id
    inquiry_models = (
        db.execute(
            select(InquiryModel)
            .where(
                InquiryModel.user_id == user_id,
                InquiryModel.tenant_id == tenant_id,
                InquiryModel.created_at >= start_date,
                InquiryModel.created_at <= end_date + timedelta(days=1),
            )
            .order_by(InquiryModel.created_at.desc())
        )
        .scalars()
        .all()
    )

    results = []
    for item in inquiry_models:
        inquiry_detail = InquiryDetail(
            id=item.uuid,
            inquiry_number=item.inquiry_number,
            question=item.question or "",
            answer=item.answer or "",
            state=item.state or "",
            status=item.status or "",
            response_at=item.response_at,
            create_at=item.created_at,
        )
        results.append(inquiry_detail)
    return results


def submit_inquiry(request: CreateInquiry, current_user: CurrentUser, db: Session):
    user_id = current_user.user_id
    tenant_id = current_user.tenant.id

    current_time = datetime.now(timezone.utc)
    inquiry = InquiryModel(
        inquiry_number=generate_inquiry_number(user_id, tenant_id, db),
        user_id=user_id,
        tenant_id=tenant_id,
        question=request.question,
        state=InquiryState.PENDING,
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(inquiry)
    db.commit()


def generate_inquiry_number(user_id: str, tenant_id: str, db: Session) -> str:
    current_time = datetime.now(timezone.utc).date()

    date_prefix = current_time.strftime("%Y%m%d")

    latest_inquiry = db.execute(
        select(InquiryModel)
        .where(
            InquiryModel.user_id == user_id,
            InquiryModel.tenant_id == tenant_id,
            InquiryModel.inquiry_number.like(f"{date_prefix}_%"),
        )
        .order_by(InquiryModel.inquiry_number.desc())
        .limit(1)
    ).scalar_one_or_none()

    if latest_inquiry and latest_inquiry.inquiry_number:
        try:
            sequence_part = str(latest_inquiry.inquiry_number).split("_")[1]
            next_sequence = int(sequence_part) + 1
        except (IndexError, ValueError):
            next_sequence = 1
    else:
        next_sequence = 1

    return f"{date_prefix}_{next_sequence:04d}"


def update_status(inquiry_id: str, request: UpdateStatusInquiry, current_user: CurrentUser, db: Session):
    if request.status:
        valid_status = {e.name for e in InquiryStatus}
        if request.status.upper() not in valid_status:
            raise ValidationException(message=INVALID_INQUIRY_STAUS)

    inquiry_model = db.execute(
        select(InquiryModel).where(
            InquiryModel.uuid == inquiry_id,
        )
    ).scalar_one_or_none()
    if not inquiry_model:
        return

    if inquiry_model.state.upper() == InquiryState.COMPLETED:
        inquiry_model.status = request.status.upper()

    db.commit()


def get_inquiry_detail(inquiry_id: str, current_user: CurrentUser, db: Session) -> InquiryDetail | None:
    inquiry_model = db.execute(
        select(InquiryModel).where(
            InquiryModel.uuid == inquiry_id,
        )
    ).scalar_one_or_none()
    if not inquiry_model:
        return None

    inquiry_detail = InquiryDetail(
        id=inquiry_model.uuid,
        inquiry_number=inquiry_model.inquiry_number,
        question=inquiry_model.question or "",
        answer=inquiry_model.answer or "",
        state=inquiry_model.state or "",
        status=inquiry_model.status or "",
        response_at=inquiry_model.response_at,
        create_at=inquiry_model.created_at,
    )
    return inquiry_detail
