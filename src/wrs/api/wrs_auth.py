from datetime import datetime, timezone

import jwt
import requests

from src.core.commons.error_message_commons import (
    FAILED_AUTH_WRS,
    FAILED_REFRESH_TOKEN_WRS,
    FAILED_SEND_OTP_WRS, FAILED_SEND_MESSAGE_WRS,
)
from src.core.commons.message_commons import ENTER_OTP
from src.core.configs import settings
from src.core.constants.external_api_constants import (
    EXTERNAL_API_HEADERS,
    SEND_SMS_API,
    WRS_ONE_MEDICS,
)
from src.core.constants.path_constants import AUTH, REFRESH
from src.core.enums.enums import WebType, CountryCode
from src.core.exception.application_exceptions import WRSException
from src.wrs.schemas.wrs_auth_schemas import WRSTokenData, WRSTokenResponse

wrs_access_token = ""
wrs_refresh_token = ""


# Send OTP to user via SMS
def sent_otp(phone: str, country_code: str, otp: str):
    payload = {
        "body": ENTER_OTP.format(otp=otp),
        "recipientNo": phone,
    }
    if country_code and country_code != CountryCode.KOREAN.value:
        payload["countryCode"] = country_code
    try:
        response = requests.post(
            WRS_ONE_MEDICS + SEND_SMS_API,
            json=payload,
            headers=EXTERNAL_API_HEADERS,
            timeout=10.0,
        )
        response.raise_for_status()

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_SEND_OTP_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_SEND_OTP_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_SEND_OTP_WRS)


def decorator_wrs_access_token(func):
    def wrapper():
        if not wrs_access_token:
            authenticate()
        else:
            decoded_wrs_token = jwt.decode(wrs_access_token, options={"verify_signature": False})
            wrs_token_data = WRSTokenData(**decoded_wrs_token)
            current = int(datetime.now(timezone.utc).timestamp())
            if wrs_token_data.exp < current:
                authenticate()
        return func()

    return wrapper


@decorator_wrs_access_token
def get_wrs_access_token():
    return wrs_access_token


# Authenticate with WRS One Medics API
def authenticate():
    global wrs_access_token, wrs_refresh_token

    payload = {
        "clientKey": settings.WRS_CLIENT_KEY,
        "clientSecret": settings.WRS_CLIENT_SECRET,
    }

    try:
        response = requests.post(
            WRS_ONE_MEDICS + AUTH,
            json=payload,
            headers=EXTERNAL_API_HEADERS,
            timeout=10.0,
        )
        response.raise_for_status()
        data = response.json()
        wrs_token = WRSTokenResponse(**data)

        wrs_access_token = wrs_token.accessToken
        wrs_refresh_token = wrs_token.refreshToken

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_AUTH_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_AUTH_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_AUTH_WRS)


def get_wrs_refresh_token():
    global wrs_access_token

    decoded_refresh = jwt.decode(wrs_refresh_token, options={"verify_signature": False})
    refresh_data = WRSTokenData(**decoded_refresh)

    current = int(datetime.now(timezone.utc).timestamp())
    if refresh_data.exp < current:
        authenticate()
        return

    payload = {"refreshToken": wrs_refresh_token}

    try:
        response = requests.post(
            WRS_ONE_MEDICS + AUTH + REFRESH,
            json=payload,
            headers=EXTERNAL_API_HEADERS,
            timeout=10.0,
        )
        response.raise_for_status()
        data = response.json()
        wrs_access_token = data.get("accessToken")

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_REFRESH_TOKEN_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_REFRESH_TOKEN_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_REFRESH_TOKEN_WRS)


def sent_message(request: dict):
    try:
        response = requests.post(
            WRS_ONE_MEDICS + SEND_SMS_API,
            json=request,
            headers=EXTERNAL_API_HEADERS,
            timeout=10.0,
        )
        response.raise_for_status()

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_SEND_MESSAGE_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_SEND_MESSAGE_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_SEND_MESSAGE_WRS)