import requests

from src.core.commons.error_message_commons import (
    FAILED_CREATE_USER_CLIENT_WRS,
    FAILED_UPDATE_USER_CLIENT_WRS,
)
from src.core.constants.external_api_constants import (
    CLIENT_USER_API,
    WRS_ONE_MEDICS,
    WRS_ONE_MEDICS_VERSION,
)
from src.core.exception.application_exceptions import WRSException
from src.wrs.api.wrs_auth import get_wrs_access_token
from src.wrs.schemas.user_schemas import ClientUser, UserBasicInfoWRS


def create_user_client(user_basic_info_wrs: UserBasicInfoWRS):
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.post(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + CLIENT_USER_API,
            json=user_basic_info_wrs.model_dump(),
            headers=headers,
            timeout=10.0,
        )
        response.raise_for_status()
        data = response.json()
        return ClientUser(**data)

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_CREATE_USER_CLIENT_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_CREATE_USER_CLIENT_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_CREATE_USER_CLIENT_WRS)


def update_user_client(params: dict):
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.put(
            WRS_ONE_MEDICS + WRS_ONE_MEDICS_VERSION + CLIENT_USER_API,
            headers=headers,
            json=params,
        )
        response.raise_for_status()

    except requests.exceptions.HTTPError as e:
        raise WRSException(FAILED_UPDATE_USER_CLIENT_WRS + f" HTTPError: {e.response.status_code} - {e.response.text}")
    except requests.exceptions.RequestException as e:
        raise WRSException(FAILED_UPDATE_USER_CLIENT_WRS + f" Request error: {e.response.status_code} - {e.response.text}")
    except Exception:
        raise WRSException(FAILED_UPDATE_USER_CLIENT_WRS)
