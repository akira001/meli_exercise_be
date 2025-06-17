from typing import List

import requests

from src.api.v1.workout.schemas.routine_schema import Workout
from src.api.v1.workout.schemas.workout_schema import WorkoutDetail
from src.core.commons.error_message_commons import (
    CLOUDFRONT_REQUEST_FAILED,
    FAILED_GET_WORKOUT_WRS,
)
from src.core.constants.external_api_constants import (
    WORKOUT,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_CLOUDFRONT_MEDIA,
    WRS_ONE_MEDICS_CLOUDFRONT_THUMB,
    WRS_ONE_MEDICS_VERSION,
    WRS_ONE_MEDICS_WORKOUT,
)
from src.core.enums.enums import MediaType, get_media_type
from src.core.exception.application_exceptions import WRSException
from src.wrs.api import get_current_date_gmt
from src.wrs.api.sign_cookie import get_sign_cookies
from src.wrs.api.wrs_auth import get_wrs_access_token


def get_workout_by_id(workout_id: str) -> Workout:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS
            + WRS_ONE_MEDICS_VERSION
            + WRS_ONE_MEDICS_WORKOUT.format(**{"id": workout_id}),
            headers=headers,
        )
        response.raise_for_status()
        return Workout.model_validate(response.json())

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_WORKOUT_WRS
            + f" By Id HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_WORKOUT_WRS
            + f" By Id Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_WORKOUT_WRS)


def get_workout(params: dict) -> List[WorkoutDetail]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + WORKOUT,
            headers=headers,
            params=params,
        )
        response.raise_for_status()
        return [WorkoutDetail.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_WORKOUT_WRS
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_WORKOUT_WRS
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_WORKOUT_WRS)


def check_media_status(media_path: str) -> int:
    sign_cookies = get_sign_cookies()
    cookie = (
        f"CloudFront-Policy={sign_cookies.cloudFrontPolicy}; "
        f"CloudFront-Signature={sign_cookies.cloudFrontSignature}; "
        f"CloudFront-Key-Pair-Id={sign_cookies.cloudFrontKeyPairId}"
    )
    headers = {
        "If-Modified-Since": get_current_date_gmt(),
        "Cookie": cookie,
    }

    wrs_one_medic_url = ""
    match get_media_type(media_path):
        case MediaType.THUMBNAIL:
            wrs_one_medic_url = WRS_ONE_MEDICS_CLOUDFRONT_THUMB + "/" + media_path
        case MediaType.MEDIA:
            wrs_one_medic_url = WRS_ONE_MEDICS_CLOUDFRONT_MEDIA + "/" + media_path

    try:
        response = requests.get(
            wrs_one_medic_url,
            headers=headers,
        )
        response.raise_for_status()
        return response.status_code

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            CLOUDFRONT_REQUEST_FAILED
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            CLOUDFRONT_REQUEST_FAILED
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(CLOUDFRONT_REQUEST_FAILED)
