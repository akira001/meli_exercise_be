from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import DUPLICATE_PHONE_NUMBER
from src.core.exception.application_exceptions import ValidationException
from src.core.models.models import UserModel


def validate_phone_number_exists(phone_number: str, db: Session) -> bool:
    exist = db.execute(
        select(func.count(UserModel.id)).where(UserModel.phone == phone_number, UserModel.deleted_at.is_(None))
    ).scalar()
    if exist > 0:
        raise ValidationException(message=DUPLICATE_PHONE_NUMBER, error_code=ErrorCode.DUPLICATE_PHONE_NUMBER)
    return False
