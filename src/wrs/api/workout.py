from typing import List

import requests
from fastapi import HTTPException

from src.api.v1.workout.schemas.routine_schema import Workout
from src.api.v1.workout.schemas.workout_schema import WorkoutDetail
from src.core.constants.external_api_constants import (
    WORKOUT,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
    WRS_ONE_MEDICS_WORKOUT,
)
from src.core.constants.message_constants import FAILED_CREATE_USER_CLIENT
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
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=502, detail=FAILED_CREATE_USER_CLIENT)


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
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=502, detail=FAILED_CREATE_USER_CLIENT)
