from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser


def get_user_notification_history(start_date: date, end_date: date, user: CurrentUser, db: Session):
    sql = text(
        """
    SELECT * FROM (
        SELECT DISTINCT ON (
            COALESCE(un.notice_uuid::text, un.uuid::text)
        )
            un.*, n.posting_start_at as admin_posting_start_at, n."type" as admin_notice_type,
            n.title as admin_notice_title, n.content_type as admin_content_type, n."content" as admin_content,
            n.is_publish_representative_image as admin_is_publish_representative_image
        FROM user_notifications un
            LEFT JOIN notices n
        ON un.notice_uuid = n.uuid
        WHERE un.user_id = :user_id
          AND un.tenant_id = :tenant_id
          AND un.created_at >= :start_date
          AND un.created_at <= :end_date
          AND (
            (un.notice_uuid IS NOT NULL
          AND n.is_displayed = true)
           OR un.notice_uuid IS NULL
            )
        ORDER BY
            COALESCE(un.notice_uuid::text, un.uuid::text),
            un.created_at DESC
    ) sub
    ORDER BY created_at DESC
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


def get_notification_detail(user_noti_uuid: str, db: Session):
    sql = text(
        """
        SELECT un.*,
               n.posting_start_at AS admin_posting_start_at,
               n.type             AS admin_notice_type,
               n.title            AS admin_notice_title,
               n.content_type     AS admin_content_type,
               n.content          AS admin_content,
               n.is_publish_representative_image AS admin_is_publish_representative_image
        FROM user_notifications un
                 LEFT JOIN
             notices n ON un.notice_uuid = n.uuid
        WHERE un.uuid = :user_noti_uuid
        """
    )

    results = db.execute(
        sql,
        {
            "user_noti_uuid": user_noti_uuid,
        },
    ).fetchall()

    return results
