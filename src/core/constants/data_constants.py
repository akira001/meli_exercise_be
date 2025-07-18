import re

PHONE_PATTERN = re.compile(r"^(?:\+?[1-9]\d{7,14}|0\d{8,10})$")
