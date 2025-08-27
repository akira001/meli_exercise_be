from datetime import date, datetime, timezone

from src.core.exception.application_exceptions import ValidationException

DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y")


def date_parser(value: str | date) -> date:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
    raise ValidationException(f"Invalid date format. Use: {', '.join(DATE_FORMATS)}")


def convert_date_to_utc_z(d: date) -> str:
    dt = datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc)
    return dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")
