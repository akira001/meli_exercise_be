from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session


def get_avg_step_count(start_date: datetime, end_date: datetime, user_id: str, tenant_id: str, db: Session):
    sql = text(
        """
        SELECT
            AVG(daily_avg_step_count) AS avg_step_count,
            AVG(daily_avg_duration_minutes) AS avg_duration_minutes,
            SUM(daily_record_count) AS total_records,
            MIN(date) AS first_date,
            MAX(date) AS last_date
        FROM (
            SELECT
                CAST(user_steps.start_at AS DATE) AS date,
                AVG(user_steps.step_count) AS daily_avg_step_count,
                AVG(EXTRACT(EPOCH FROM (user_steps.end_at - user_steps.start_at)) / 60) AS daily_avg_duration_minutes,
                COUNT(*) AS daily_record_count
            FROM
                user_steps
            WHERE
                user_steps.user_id = :user_id
              AND user_steps.tenant_id = :tenant_id
              AND user_steps.step_count IS NOT NULL
              AND user_steps.step_count > 0
              AND user_steps.start_at >= :start_date
              AND user_steps.start_at < :end_date
            GROUP BY
                CAST(user_steps.start_at AS DATE)
        ) AS daily_averages;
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
    ).fetchone()

    return results
