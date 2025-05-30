import requests
from fastapi import HTTPException

from src.core.constants.external_api_constants import CLIENT_USER_API, WRS_ONE_MEDICS
from src.core.constants.message_constants import FAILED_CREATE_USER_CLIENT
from src.wrs.api.user.user_schemas import UserBasicInfoWRS, ClientUser
from src.wrs.auth.wrs_auth import get_wrs_access_token
from src.core.constants.path_constants import V1

def create_user_client(user_basic_info_wrs: UserBasicInfoWRS):
    wrs_access_token = get_wrs_access_token()
    headers = {"Authorization": "Bearer " + wrs_access_token}
    try:
        response = requests.post(WRS_ONE_MEDICS+V1+CLIENT_USER_API,
                             json=user_basic_info_wrs.model_dump(),
                             headers=headers,
                             timeout=10.0)
        response.raise_for_status()
        data = response.json()
        print(f":Create a client user success {response.status_code}, text: {response.text}")
        return ClientUser(**data)

    except requests.exceptions.RequestException:
        raise HTTPException(status_code=502, detail=FAILED_CREATE_USER_CLIENT)
