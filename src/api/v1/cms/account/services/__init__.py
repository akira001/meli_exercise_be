import json
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.configs import settings
from src.core.enums.enums import WebType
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


def list_to_json(items: Optional[List[Any]]) -> Optional[str]:
    if items is None:
        return None

    if not items:
        return ""

    serialized = []
    for x in items:
        if isinstance(x, CamelCaseModel) and hasattr(x, "model_dump"):
            serialized.append(x.model_dump())
        else:
            serialized.append(x)

    return json.dumps(serialized, ensure_ascii=False)


def get_web_url(web_type: WebType):
    if web_type == WebType.AGENCY:
        return settings.AGENCY_WEB_URL or ""
    elif web_type == WebType.SERVICE:
        return settings.SERVICE_WEB_URL or ""
    return ""
