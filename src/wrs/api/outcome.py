import requests

from src.core.commons.error_message_commons import (
    FAILED_SEND_FEEDBACK_WRS,
    FAILED_SEND_STEP_INFO_WRS,
    FAILED_SEND_WORKOUT_OUTCOME_WRS,
)
from src.core.constants.external_api_constants import (
    FEEDBACK,
    OUTCOME,
    STEP_INFO,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
)
from src.core.exception.application_exceptions import WRSException
from src.wrs.api.wrs_auth import get_wrs_access_token


def send_workout_outcome(params: dict):
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.post(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + OUTCOME,
            headers=headers,
            json=params,
        )
        response.raise_for_status()

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_SEND_WORKOUT_OUTCOME_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_SEND_WORKOUT_OUTCOME_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_SEND_WORKOUT_OUTCOME_WRS)


def send_feedback(params: dict):
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.post(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + OUTCOME + FEEDBACK,
            headers=headers,
            json=params,
        )
        response.raise_for_status()

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_SEND_FEEDBACK_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_SEND_FEEDBACK_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_SEND_FEEDBACK_WRS)


def send_step_count(params: dict):
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.post(WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + OUTCOME + STEP_INFO, headers=headers, json=params)
        response.raise_for_status()

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_SEND_STEP_INFO_WRS + f" By Id HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_SEND_STEP_INFO_WRS + f" By Id Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_SEND_STEP_INFO_WRS)
