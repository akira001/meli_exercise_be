from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session


def get_total_step_count(start_time: datetime, end_time: datetime, user_id: str, tenant_id: str, db: Session):
    sql = text(
        """
        SELECT
            CAST(SUM(user_steps.step_count) AS INTEGER) AS total_steps,
            CAST(SUM(ROUND(EXTRACT(EPOCH FROM (user_steps.end_at - user_steps.start_at)))) AS INTEGER) AS total_duration_seconds
        FROM
            user_steps
        WHERE
              user_steps.user_id = :user_id
              AND user_steps.tenant_id = :tenant_id
              AND user_steps.step_count IS NOT NULL
              AND user_steps.step_count > 0
              AND user_steps.start_at >= :start_time
              AND user_steps.start_at < :end_time;
        """
    )

    results = db.execute(
        sql,
        {
            "tenant_id": tenant_id,
            "user_id": user_id,
            "start_time": start_time,
            "end_time": end_time,
        },
    ).fetchone()

    return results
