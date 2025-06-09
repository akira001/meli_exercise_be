from typing import List

import requests

from src.api.v1.workout.schemas.treatment_schema import Treatment
from src.core.commons.error_message_commons import FAILED_GET_TREATMENT_WRS
from src.core.constants.external_api_constants import (
    TREATMENT,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
)
from src.core.exception.application_exceptions import WRSException
from src.wrs.api.wrs_auth import get_wrs_access_token


def get_treatment() -> List[Treatment]:
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.get(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + TREATMENT, headers=headers
        )
        response.raise_for_status()
        return [Treatment.model_validate(item) for item in response.json()]

    except requests.exceptions.HTTPError as e:
        raise WRSException(
            FAILED_GET_TREATMENT_WRS
            + f" HTTPError: {e.response.status_code} - {e.response.text}"
        )
    except requests.exceptions.RequestException as e:
        raise WRSException(
            FAILED_GET_TREATMENT_WRS
            + f" Request error: {e.response.status_code} - {e.response.text}"
        )
    except Exception:
        raise WRSException(FAILED_GET_TREATMENT_WRS)
