from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.core.models.models import UserModel

DATETIME_UTC_FORMAT = "%Y-%m-%dT%H:%M:%S.%f"


def init_user_uuid(current_user: CurrentUser, db: Session) -> str | None:
    user_uuid = current_user.user_uuid
    return (
        user_uuid
        if user_uuid
        else db.query(UserModel).filter(UserModel.id == current_user.user_id).first().user_id_recommendation
    )


def format_datetime_utc(dt: datetime) -> str:
    dt = dt.astimezone(timezone.utc)
    return dt.strftime(DATETIME_UTC_FORMAT)[:-3] + "Z"
