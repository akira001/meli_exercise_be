from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session


def get_step_count_with_hour(start_date: date, end_date: date, user_id: str, tenant_id: str, db: Session):
    sql = text(
        """
        SELECT DISTINCT ON (CAST (user_steps.start_at AS DATE), EXTRACT (hour FROM user_steps.start_at))
            CAST (user_steps.start_at AS DATE) AS date,
            EXTRACT (hour FROM user_steps.start_at) AS hour,
            user_steps.start_at,
            user_steps.end_at,
            user_steps.step_count
        FROM user_steps
        WHERE
            user_steps.user_id = :user_id
          AND user_steps.tenant_id = :tenant_id
          AND user_steps.step_count IS NOT NULL
          AND user_steps.step_count > 0
          AND user_steps.start_at >= :start_date
          AND user_steps.start_at < :end_date
        ORDER BY
            CAST (user_steps.start_at AS DATE),
            EXTRACT (hour FROM user_steps.start_at),
            user_steps.start_at DESC;
        """
    )

    results = db.execute(
        sql,
        {
            "tenant_id": tenant_id,
            "user_id": user_id,
            "start_date": start_date,
            "end_date": end_date + timedelta(days=1),
        },
    ).fetchall()

    return results
