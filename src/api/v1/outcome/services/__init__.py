from datetime import datetime, timezone

DATETIME_UTC_FORMAT = "%Y-%m-%dT%H:%M:%S.%f"


def format_datetime_utc(dt: datetime) -> str:
    dt = dt.astimezone(timezone.utc)
    return dt.strftime(DATETIME_UTC_FORMAT)[:-3] + "Z"
