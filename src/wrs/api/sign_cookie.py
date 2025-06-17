import base64
import binascii
import json
from datetime import datetime, timezone
from json import JSONDecodeError

import requests

from src.api.v1.workout.schemas.sign_cookies_schema import CloudFrontSignedUrl
from src.core.commons.error_message_commons import FAILED_GET_SIGNED_COOKIE_WRS
from src.core.constants.external_api_constants import (
    SIGNED_COOKIES,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
)
from src.core.exception.application_exceptions import WRSException
from src.wrs.api.wrs_auth import get_wrs_access_token

cloud_front_policy = ""
cloud_front_signature = ""
cloud_frontKey_pair_id = ""


def get_wrs_sign_cookies():
    global cloud_front_policy, cloud_front_signature, cloud_frontKey_pair_id
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + SIGNED_COOKIES, headers=headers
        )
        response.raise_for_status()
        data = response.json()
        cloud_front_policy = data["CloudFront-Policy"]
        cloud_front_signature = data["CloudFront-Signature"]
        cloud_frontKey_pair_id = data["CloudFront-Key-Pair-Id"]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_SIGNED_COOKIE_WRS
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_SIGNED_COOKIE_WRS
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_SIGNED_COOKIE_WRS)


def decorator_sign_cookies(func):
    def wrapper():
        if not cloud_front_policy:
            get_wrs_sign_cookies()
        else:
            try:
                policy_replace = cloud_front_policy.replace("_", "=")
                data = json.loads(
                    base64.urlsafe_b64decode(policy_replace).decode("utf-8")
                )
                exp = data["Statement"][0]["Condition"]["DateLessThan"]["AWS:EpochTime"]
                current = int(datetime.now(timezone.utc).timestamp())
                if exp < current:
                    get_wrs_sign_cookies()
            except (JSONDecodeError, binascii.Error, Exception):
                get_wrs_sign_cookies()
        return func()

    return wrapper


@decorator_sign_cookies
def get_sign_cookies() -> CloudFrontSignedUrl:
    return CloudFrontSignedUrl(
        cloudFrontPolicy=cloud_front_policy,
        cloudFrontSignature=cloud_front_signature,
        cloudFrontKeyPairId=cloud_frontKey_pair_id,
    )
