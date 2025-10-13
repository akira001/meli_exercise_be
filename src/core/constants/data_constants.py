import re

PHONE_PATTERN = re.compile(r"^(?:\+?[1-9]\d{7,14}|0\d{8,10})$")
PHONE_DEFAULT = "00000000000"
MONTH_FORMAT = "%Y-%m"
UTC_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


COUNTRY_CODE_TO_TIMEZONE = {
    84: "GMT +7",  # Vietnam
    82: "GMT +9",  # South Korea
}

ROOT_PHONE = {
    "AGENCY": "01111111111",
    "SERVICE": "02222222222",
    "USER": "01234567899",
}

OTP_EXPIRY_SECONDS = 180
OTP_DEFAULT = "1234"
MAX_ATTEMPTS = 3
