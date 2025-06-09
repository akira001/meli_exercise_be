from typing import List

import requests

from src.api.v1.workout.schemas.equipment_schema import EquipmentDetail, EquipmentItem
from src.core.commons.error_message_commons import FAILED_GET_EQUIPMENT_WRS
from src.core.constants.external_api_constants import (
    EQUIPMENT,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
    WRS_ONE_MEDICS_WORKOUT_EQUIPMENT,
)
from src.core.exception.application_exceptions import WRSException
from src.wrs.api.wrs_auth import get_wrs_access_token


def get_equipments(params: dict) -> List[EquipmentItem]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + EQUIPMENT,
            headers=headers,
            params=params,
        )
        response.raise_for_status()
        return [EquipmentItem.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_EQUIPMENT_WRS
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_EQUIPMENT_WRS
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_EQUIPMENT_WRS)


def get_equipment_by_id(equipment_id: str) -> List[EquipmentDetail]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS
            + WRS_ONE_MEDICS_VERSION
            + WRS_ONE_MEDICS_WORKOUT_EQUIPMENT.format(**{"equipmentId": equipment_id}),
            headers=headers,
        )
        response.raise_for_status()
        return [EquipmentDetail.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_EQUIPMENT_WRS
            + f" By Id HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_EQUIPMENT_WRS
            + f" By Id Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_EQUIPMENT_WRS)
