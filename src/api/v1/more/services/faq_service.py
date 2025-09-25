from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.more.schemas.faq_schema import UserFaqItem
from src.core.models.models import FaqManagementModel


def get_user_faqs(current_user: CurrentUser, db: Session) -> List[UserFaqItem]:
    faq_models = (
        db.execute(select(FaqManagementModel).where(FaqManagementModel.is_displayed).order_by(FaqManagementModel.position.asc()))
        .scalars()
        .all()
    )

    results = []
    for item in faq_models:
        results.append(
            UserFaqItem(
                id=item.uuid,
                category=item.category,
                question=item.question,
                answer=item.answer,
                position=item.position,
            )
        )
    return results
