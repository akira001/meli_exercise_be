from typing import List

import requests

from src.api.v1.workout.schemas.routine_schema import RoutineItemWrs
from src.core.commons.error_message_commons import (
    FAILED_GET_WORKOUT_ROUTINE_MORE_WRS,
    FAILED_GET_WORKOUT_ROUTINE_WRS,
)
from src.core.constants.external_api_constants import (
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_ROUTINE_MORE,
    WRS_ONE_MEDICS_ROUTINE_RECOMMEND,
    WRS_ONE_MEDICS_VERSION,
)
from src.core.exception.application_exceptions import WRSException
from src.wrs.api.wrs_auth import get_wrs_access_token


def get_workout_routine(user_uuid: str | None) -> List[RoutineItemWrs]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + WRS_ONE_MEDICS_ROUTINE_RECOMMEND.format(**{"userUuid": user_uuid}),
            headers=headers,
        )
        response.raise_for_status()
        return [RoutineItemWrs.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_GET_WORKOUT_ROUTINE_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_GET_WORKOUT_ROUTINE_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_GET_WORKOUT_ROUTINE_WRS)


def get_workout_routine_more(user_uuid: str | None) -> RoutineItemWrs:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + WRS_ONE_MEDICS_ROUTINE_MORE.format(**{"userUuid": user_uuid}),
            headers=headers,
        )
        response.raise_for_status()
        return RoutineItemWrs.model_validate(response.json()[0] if response.json() else {})

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_GET_WORKOUT_ROUTINE_MORE_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_GET_WORKOUT_ROUTINE_MORE_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_GET_WORKOUT_ROUTINE_MORE_WRS)
