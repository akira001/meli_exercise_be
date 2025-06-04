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


def get_sign_cookies() -> CloudFrontSignedUrl:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + SIGNED_COOKIES, headers=headers
        )
        response.raise_for_status()
        data = response.json()
        return CloudFrontSignedUrl(
            cloudFrontPolicy=data["CloudFront-Policy"],
            cloudFrontSignature=data["CloudFront-Signature"],
            cloudFrontKeyPairId=data["CloudFront-Key-Pair-Id"],
        )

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
