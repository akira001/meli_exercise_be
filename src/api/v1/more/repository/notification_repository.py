from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser


def get_user_notification_history(start_date: date, end_date: date, user: CurrentUser, db: Session):
    sql = text(
        """
        SELECT un.*, n.posting_start_at
        FROM user_notifications un
                 LEFT JOIN notices n ON un.notice_uuid = n.uuid
        WHERE un.user_id = :user_id
          AND un.tenant_id = :tenant_id
          AND un.created_at >= :start_date
          AND un.created_at <= :end_date
          AND (
            (un.notice_uuid IS NOT NULL AND n.is_displayed = true)
                OR un.notice_uuid IS NULL
            )
        ORDER BY un.created_at DESC
    """
    )

    results = db.execute(
        sql,
        {
            "tenant_id": user.tenant.id,
            "user_id": user.user_id,
            "start_date": start_date,
            "end_date": end_date + timedelta(days=1),
        },
    ).fetchall()

    return results
