import requests
from fastapi import HTTPException

from src.core.constants.external_api_constants import SEND_SMS_API, EXTERNAL_API_HEADERS
from src.core.constants.message_constants import ENTER_OTP, OTP_SENT_FAILED


# Send OTP to user via SMS
def sent_otp(phone: str, country_code: str, otp: str):
    if not country_code:
        country_code = "82"

    payload = {
        "body": ENTER_OTP.format(otp=otp),
        "recipientNo": phone,
        "countryCode": country_code
    }
    try:
        response = requests.post(
            SEND_SMS_API,
            json=payload,
            headers=EXTERNAL_API_HEADERS,
            timeout=10.0
        )
        response.raise_for_status()

        print(f"payload: {payload}")
        print(f"SMS API response status: {response.status_code}, text: {response.text}")
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=502, detail=OTP_SENT_FAILED)
