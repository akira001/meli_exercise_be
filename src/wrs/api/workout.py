from typing import List

import requests

from src.api.v1.workout.schemas.routine_schema import Workout
from src.api.v1.workout.schemas.workout_schema import WorkoutDetail
from src.core.commons.error_message_commons import FAILED_GET_WORKOUT_WRS
from src.core.constants.external_api_constants import (
    WORKOUT,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
    WRS_ONE_MEDICS_WORKOUT,
)
from src.core.exception.application_exceptions import WRSException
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
