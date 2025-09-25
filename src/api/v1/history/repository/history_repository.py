from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser


def get_history_record(start_date: date, end_date: date, user: CurrentUser, db: Session):
    sql = text(
        """
        WITH RECURSIVE routine_roots(uuid, routine_ref_uuid, root_uuid, tenant_id, user_id) AS (
            SELECT uuid,
                   routine_ref_uuid,
                   uuid AS root_uuid,
                   tenant_id,
                   user_id
            FROM routines
            WHERE routine_ref_uuid IS NULL
              AND tenant_id = :tenant_id
              AND user_id = :user_id

            UNION ALL

            SELECT r.uuid,
                   r.routine_ref_uuid,
                   rr.root_uuid,
                   r.tenant_id,
                   r.user_id
            FROM routines r
            JOIN routine_roots rr ON r.routine_ref_uuid = rr.uuid
              AND r.tenant_id = rr.tenant_id
              AND r.user_id = rr.user_id
            WHERE r.tenant_id = :tenant_id
              AND r.user_id = :user_id
        ),
        ranked_routines AS (
            SELECT r.uuid,
                   rr.root_uuid,
                   ROW_NUMBER() OVER (
                       PARTITION BY DATE(r.created_at), rr.root_uuid
                       ORDER BY r.created_at DESC
                   ) AS rn
            FROM routines r
            JOIN routine_roots rr ON r.uuid = rr.uuid
            WHERE r.user_id = :user_id
              AND r.tenant_id = :tenant_id
              AND r.created_at IS NOT NULL
              AND r.created_at >= :start_date
              AND r.created_at < :end_date
        ),
        distinct_routines AS (
            SELECT uuid, root_uuid
            FROM ranked_routines
            WHERE rn = 1
        ),
        routines_with_completed_workouts AS (
            SELECT DISTINCT dr.uuid, dr.root_uuid
            FROM distinct_routines dr
            JOIN workouts w ON w.routine_id = dr.uuid
            WHERE w.user_id = :user_id
              AND w.tenant_id = :tenant_id
              AND w.is_done = true
        )
        (
            SELECT r.uuid AS routine_uuid,
                   r.user_id,
                   r.tenant_id,
                   r.updated_at AS routine_updated_at,
                   r.thumbnail AS routine_thumbnail,
                   r.duration AS routine_duration,
                   r.body_parts AS routine_body_parts,
                   r.equipments AS routine_equipments,
                   r.performances AS routine_performances,
                   r.created_at AS routine_created_at,
                   r.division_type AS routine_division_type,
                   r.uuid_wrs AS routine_uuid_wrs,
                   w.uuid_wrs AS workout_uuid_wrs,
                   w.progress_duration,
                   w.created_at AS workout_created_at,
                   w.duration AS workout_duration,
                   w.thumbnail AS workout_thumbnail,
                   w.equipments AS workout_equipments,
                   w.body_parts AS workout_body_parts,
                   w.performances AS workout_performances,
                   w.is_done AS workout_is_done,
                   rwcw.root_uuid
            FROM routines r
            JOIN routines_with_completed_workouts rwcw ON r.uuid = rwcw.uuid
            JOIN workouts w ON w.user_id = r.user_id
              AND w.tenant_id = r.tenant_id
              AND w.routine_id = r.uuid
            ORDER BY r.created_at DESC, w.created_at ASC
        )
        UNION ALL
        (
            SELECT DISTINCT ON (DATE(w.created_at), w.uuid_wrs)
                   NULL AS routine_uuid,
                   NULL AS user_id,
                   NULL AS tenant_id,
                   NULL AS routine_updated_at,
                   NULL AS routine_thumbnail,
                   NULL AS routine_duration,
                   NULL AS routine_body_parts,
                   NULL AS routine_equipments,
                   NULL AS routine_performances,
                   NULL AS routine_created_at,
                   NULL AS routine_division_type,
                   NULL AS routine_uuid_wrs,
                   w.uuid_wrs AS workout_uuid_wrs,
                   w.progress_duration,
                   w.created_at AS workout_created_at,
                   w.duration AS workout_duration,
                   w.thumbnail AS workout_thumbnail,
                   w.equipments AS workout_equipments,
                   w.body_parts AS workout_body_parts,
                   w.performances AS workout_performances,
                   w.is_done AS workout_is_done,
                   NULL AS root_uuid
            FROM workouts w
            WHERE w.user_id = :user_id
              AND w.tenant_id = :tenant_id
              AND w.routine_id IS NULL
              AND w.is_done = true
              AND w.progress_duration IS NOT NULL
              AND w.created_at >= :start_date
              AND w.created_at < :end_date
            ORDER BY DATE(w.created_at) DESC, w.uuid_wrs DESC, w.created_at DESC
        )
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
