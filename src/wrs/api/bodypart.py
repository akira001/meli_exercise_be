from typing import List
import requests
from fastapi import HTTPException

from src.core.constants.external_api_constants import WRS_ONE_MEDICS, WRS_ONE_MEDICS_VERSION, WRS_ONE_MEDICS_WORKOUT_BODY_PART, BODY_PART
from src.core.constants.message_constants import FAILED_CREATE_USER_CLIENT
from src.wrs.api.wrs_auth import get_wrs_access_token
from src.api.v1.workout.schemas.body_part_schema import BodyPartDetail, BodyPartItem

def get_body_part_by_id(body_part_id: str) -> List[BodyPartDetail]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + WRS_ONE_MEDICS_WORKOUT_BODY_PART.format(**{
            "bodypartId": body_part_id
        }), headers=headers)
        response.raise_for_status()
        return [BodyPartDetail.model_validate(item) for item in response.json()]
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=502, detail=FAILED_CREATE_USER_CLIENT)


def get_body_part(params: dict) -> List[BodyPartItem]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + BODY_PART, headers=headers, params=params)
        response.raise_for_status()
        return [BodyPartItem.model_validate(item) for item in response.json()]
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=502, detail=FAILED_CREATE_USER_CLIENT)
