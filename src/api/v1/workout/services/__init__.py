from sqlalchemy.orm import Session
from src.core.models.models import User
from src.api.auth.schemas.auth_schemas import CurrentUser


def init_user_uuid(current_user : CurrentUser, db: Session) -> str | None:
    user_uuid = current_user.user_uuid
    return user_uuid if user_uuid else db.query(User).filter(User.id == current_user.user_id).first().user_id_recommendation