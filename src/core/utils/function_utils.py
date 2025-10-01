import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import (
    DUPLICATE_PHONE_NUMBER,
    EXCEED_FILE_SIZE_LIMIT,
    UNSUPPORTED_EXTENSION_IMG,
)
from src.core.configs import settings
from src.core.exception.application_exceptions import ValidationException
from src.core.models.models import UserModel


def validate_phone_number_exists(phone_number: str, db: Session) -> bool:
    exist = db.execute(
        select(func.count(UserModel.id)).where(UserModel.phone == phone_number, UserModel.deleted_at.is_(None))
    ).scalar()
    if exist > 0:
        raise ValidationException(message=DUPLICATE_PHONE_NUMBER, error_code=ErrorCode.DUPLICATE_PHONE_NUMBER)
    return False


def validate_file(file, content: bytes):

    file_size = len(content)
    if file_size > settings.MAX_FILE_SIZE:
        raise ValidationException(
            message=EXCEED_FILE_SIZE_LIMIT.format(FILE_NAME=file.filename), error_code=ErrorCode.VALIDATION_FAILED
        )

    ext = file.filename.lower().rsplit(".", 1)[-1]
    ext = f".{ext}"
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise ValidationException(
            message=UNSUPPORTED_EXTENSION_IMG.format(FILE_NAME=file.filename, ALLOWED_EXTENSIONS=settings.ALLOWED_EXTENSIONS),
            error_code=ErrorCode.VALIDATION_FAILED,
        )

    return file_size / 1024


def is_base64_image(src: str) -> bool:
    """
    Check if the src is a base64 encoded image.
    """
    if not src:
        return False
    return bool(re.match(r"^data:image/\w+;base64,", src))


def is_public_url(src: str) -> bool:
    """
    Check if the src is a public HTTP/HTTPS URL.
    """
    if not src:
        return False
    return src.startswith("http://") or src.startswith("https://")
