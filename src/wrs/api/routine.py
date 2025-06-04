from typing import List
import requests
from fastapi import HTTPException

from src.core.constants.external_api_constants import WRS_ONE_MEDICS, WRS_ONE_MEDICS_VERSION, WRS_ONE_MEDICS_WORKOUT_ROUTINE
from src.core.constants.message_constants import FAILED_CREATE_USER_CLIENT
from src.wrs.api.wrs_auth import get_wrs_access_token
from src.api.v1.workout.schemas.routine_schema import RoutineItem

def get_workout_routine(user_uuid: str | None) -> List[RoutineItem]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + WRS_ONE_MEDICS_WORKOUT_ROUTINE.format(**{
            "userUuid": user_uuid
        }), headers=headers)
        response.raise_for_status()
        return [RoutineItem.model_validate(item) for item in response.json()]
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=502, detail=FAILED_CREATE_USER_CLIENT)
