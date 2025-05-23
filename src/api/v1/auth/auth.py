import random
from typing import Tuple

from sqlalchemy.orm import Session
from fastapi import HTTPException
from src.api.v1.auth.schemas.auth_schemas import TokenResponse
from src.core.constants.message_constants import ACCOUNT_DEACTIVATED, WRONG_OTP_ATTEMPT, \
    INVALID_PHONE_FORMAT, PHONE_NOT_FOUND, USER_NOT_FOUND, INVALID_REFRESH_TOKEN, \
    REFRESHED_TOKEN_EXPIRED, INVALID_TOKE_TYPE
from src.core.models.models import User
import re
from jwt import encode, decode, ExpiredSignatureError
from datetime import datetime, timedelta, timezone
from src.core.configs import settings
from src.wrs.auth import wrs_auth

PHONE_PATTERN = re.compile(r'^(?:\+?[1-9]\d{7,14}|0\d{8,10})$')
MAX_ATTEMPTS = 3
otp_attempts = {}
banned_numbers = set()


def create_otp(phone: str, country_code: str, db: Session):
    if not PHONE_PATTERN.match(phone):
        raise HTTPException(status_code=400, detail=INVALID_PHONE_FORMAT)

    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        raise HTTPException(status_code=404, detail=PHONE_NOT_FOUND)

    otp = str(random.randint(1000, 9999))
    user.otp = otp
    db.commit()
    db.refresh(user)

    wrs_auth.sent_otp(phone, country_code, otp)


def verify_otp_and_login(phone: str, otp: str, db: Session):
    if phone in banned_numbers:
        raise HTTPException(status_code=403, detail=ACCOUNT_DEACTIVATED.format(ATTEMPT=MAX_ATTEMPTS))

    user = db.query(User).filter(User.phone == phone).first()

    if not user:
        raise HTTPException(status_code=404, detail=USER_NOT_FOUND)

    count = otp_attempts.get(phone, 0)
    if user.otp != otp:
        count += 1
        otp_attempts[phone] = count

        if count < MAX_ATTEMPTS:
            raise HTTPException(status_code=403,
                                detail=WRONG_OTP_ATTEMPT.format(ATTEMPT=count, ATTEMPT_REMAINING=MAX_ATTEMPTS - count))

        banned_numbers.add(phone)
        raise HTTPException(status_code=403, detail=ACCOUNT_DEACTIVATED.format(ATTEMPT=MAX_ATTEMPTS))

    otp_attempts.pop(phone, None)
    banned_numbers.discard(phone)
    access_token, refresh_token_data = create_token(user)

    return TokenResponse(access_token=access_token, refresh_token=refresh_token_data)


def create_token(user) -> Tuple[str, str]:
    access_exp = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_exp = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAY)

    access_payload = {
        "user_id": str(user.id),
        "phone": user.phone,
        "role": {
            "name": user.role.name,
            "code": user.role.code
        },
        "tenant": {
            "id": user.tenant.id,
            "name": user.tenant.name
        },
        "exp": int(access_exp.timestamp())
    }
    refresh_payload = {
        "user_id": str(user.id),
        "type": "refresh",
        "exp": int(refresh_exp.timestamp())
    }

    access_token = encode(access_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    refresh_token_data = encode(refresh_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return access_token, refresh_token_data


def refresh_token(refresh_token_data: str, db: Session):
    try:
        access_exp = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        decoded = decode(refresh_token_data, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if decoded.get("type") != "refresh":
            raise HTTPException(status_code=400, detail=INVALID_TOKE_TYPE)

        user_id = decoded.get("user_id")
        user = db.query(User).filter(User.id == user_id).first()

        if not user:
            raise HTTPException(status_code=404, detail=USER_NOT_FOUND)

        access_payload = {
            "user_id": user_id,
            "phone": user.phone,
            "role": {
                "name": user.role.name,
                "code": user.role.code
            },
            "tenant": {
                "id": user.tenant.id,
                "name": user.tenant.name
            },
            "exp": int(access_exp.timestamp())
        }

        access_token = encode(access_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token_data)

    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail=REFRESHED_TOKEN_EXPIRED)
    except Exception:
        raise HTTPException(status_code=400, detail=INVALID_REFRESH_TOKEN)
