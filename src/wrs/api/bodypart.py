from typing import List

import requests

from src.api.v1.workout.schemas.body_part_schema import (
    BodyPartDetail,
    BodyPartItem,
    BodyPartRegionDetail,
    BodyPartRegionItem,
)
from src.core.commons.error_message_commons import (
    FAILED_GET_BODY_PART_REGION_WRS,
    FAILED_GET_BODY_PART_WRS,
    FAILED_GET_WORKOUT_BODY_PART_REGION_WRS,
)
from src.core.constants.external_api_constants import (
    BODY_PART,
    BODY_PART_REGION,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
    WRS_ONE_MEDICS_WORKOUT_BODY_PART,
    WRS_ONE_MEDICS_WORKOUT_BODY_PART_REGION,
)
from src.core.exception.application_exceptions import WRSException
from src.wrs.api.wrs_auth import get_wrs_access_token


def get_body_part_by_id(body_part_id: str) -> List[BodyPartDetail]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS
            + WRS_ONE_MEDICS_VERSION
            + WRS_ONE_MEDICS_WORKOUT_BODY_PART.format(**{"bodypartId": body_part_id}),
            headers=headers,
        )
        response.raise_for_status()
        return [BodyPartDetail.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_BODY_PART_WRS
            + f" By Id HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_BODY_PART_WRS
            + f" By Id Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_BODY_PART_WRS)


def get_body_part(params: dict) -> List[BodyPartItem]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + BODY_PART,
            headers=headers,
            params=params,
        )
        response.raise_for_status()
        return [BodyPartItem.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_BODY_PART_WRS
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_BODY_PART_WRS
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_BODY_PART_WRS)


def get_body_part_region() -> List[BodyPartRegionItem]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + BODY_PART_REGION, headers=headers
        )
        response.raise_for_status()
        return [BodyPartRegionItem.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_BODY_PART_REGION_WRS
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_BODY_PART_REGION_WRS
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_BODY_PART_REGION_WRS)


def get_workout_by_body_part_region(region: str) -> List[BodyPartRegionDetail]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS
            + WRS_ONE_MEDICS_VERSION
            + WRS_ONE_MEDICS_WORKOUT_BODY_PART_REGION.format(**{"region": region}),
            headers=headers,
        )
        response.raise_for_status()
        return [BodyPartRegionDetail.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_WORKOUT_BODY_PART_REGION_WRS
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_WORKOUT_BODY_PART_REGION_WRS
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_WORKOUT_BODY_PART_REGION_WRS)
