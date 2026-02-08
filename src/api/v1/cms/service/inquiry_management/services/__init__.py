from datetime import datetime, timezone


def get_inquiry_waiting_time(created_at: datetime, response_at: datetime | None) -> int:
    current_time = datetime.now(timezone.utc)
    created_at_utc = created_at.replace(tzinfo=timezone.utc)
    if response_at:
        waiting_time = max(1, int((response_at - created_at).total_seconds()))
    else:
        waiting_time = max(1, int((current_time - created_at_utc).total_seconds()))

    return waiting_time
