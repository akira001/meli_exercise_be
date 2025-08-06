import re

PHONE_PATTERN = re.compile(r"^(?:\+?[1-9]\d{7,14}|0\d{8,10})$")
PHONE_DEFAULT = "00000000000"
MONTH_FORMAT = "%Y-%m"

COUNTRY_CODE_TO_TIMEZONE = {
    84: "GMT +7",  # Vietnam
    82: "GMT +9",  # South Korea
}
