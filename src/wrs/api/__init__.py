from datetime import datetime, timezone

GMT_HEADER_DATE_FORMAT = "%a, %d %b %Y %H:%M:%S GMT"


def get_current_date_gmt() -> str:
    date = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0)
    return date.strftime(GMT_HEADER_DATE_FORMAT)
