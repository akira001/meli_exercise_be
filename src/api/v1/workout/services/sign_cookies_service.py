from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.sign_cookies_schema import CloudFrontSignedUrl
from src.wrs.api import sign_cookie as external_service


def get_sign_cookies(current_user: CurrentUser, db: Session) -> CloudFrontSignedUrl:
    return external_service.get_sign_cookies()
