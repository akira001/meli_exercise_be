from sqlalchemy import bindparam, text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser


def get_progress_workout_body_part(uuid_wrs_list, user: CurrentUser, db: Session):
    sql = text(
        """
        SELECT DISTINCT ON (w.uuid_wrs)
            w.uuid_wrs,
            MAX(w.progress_duration) as progress_duration
        FROM workouts w
        WHERE w.user_id = :user_id
          AND w.tenant_id = :tenant_id
          AND w.routine_id IS NULL
          AND w.uuid_wrs IN :uuid_wrs_list
        GROUP BY w.uuid_wrs, DATE(w.created_at)
        ORDER BY w.uuid_wrs, DATE(w.created_at) desc
        """
    ).bindparams(bindparam("uuid_wrs_list", expanding=True))

    results = db.execute(
        sql,
        {
            "tenant_id": user.tenant.id,
            "user_id": user.user_id,
            "uuid_wrs_list": uuid_wrs_list,
        },
    ).fetchall()

    return results
