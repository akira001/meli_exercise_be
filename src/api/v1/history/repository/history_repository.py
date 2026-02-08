from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser


def get_history_record(start_date: date, end_date: date, user: CurrentUser, db: Session):
    sql = text(
        """
            WITH RECURSIVE routine_roots AS (
            SELECT uuid, routine_ref_uuid, uuid AS root_uuid, tenant_id, user_id
            FROM routines
            WHERE routine_ref_uuid IS NULL
              AND tenant_id = :tenant_id
              AND user_id = :user_id

            UNION ALL

            SELECT r.uuid, r.routine_ref_uuid, rr.root_uuid, r.tenant_id, r.user_id
            FROM routines r
            JOIN routine_roots rr ON r.routine_ref_uuid = rr.uuid
            WHERE r.tenant_id = :tenant_id
              AND r.user_id = :user_id
        ),
        -- Count completed workouts per routine
        routine_completed_counts AS (
            SELECT
                r.uuid AS routine_id,
                COUNT(*) FILTER (WHERE w.is_done = true) AS completed_count
            FROM routines r
            LEFT JOIN workouts w ON w.routine_id = r.uuid
                AND w.user_id = :user_id
                AND w.tenant_id = :tenant_id
            WHERE r.user_id = :user_id
              AND r.tenant_id = :tenant_id
            GROUP BY r.uuid
        ),
        -- Select routine per day
        daily_selected_routines AS (
            SELECT DISTINCT ON (DATE(r.created_at), rr.root_uuid)
                   r.uuid,
                   rr.root_uuid,
                   r.created_at
            FROM routines r
            JOIN routine_roots rr ON r.uuid = rr.uuid
            JOIN routine_completed_counts rcc ON r.uuid = rcc.routine_id
            WHERE r.user_id = :user_id
              AND r.tenant_id = :tenant_id
              AND r.created_at >= :start_date
              AND r.created_at < :end_date
              AND rcc.completed_count > 0
            ORDER BY DATE(r.created_at), rr.root_uuid,
                     rcc.completed_count DESC, r.created_at DESC
        ),
        max_workout_progress AS (
            SELECT
                w.routine_id,
                w.uuid_wrs,
                MAX(COALESCE(w.progress_duration, 0)) AS max_progress
            FROM workouts w
            JOIN daily_selected_routines dsr ON w.routine_id = dsr.uuid
            WHERE w.user_id = :user_id
              AND w.tenant_id = :tenant_id
            GROUP BY w.routine_id, w.uuid_wrs
        ),

        -- Routine workouts with details
        routine_workout_data AS (
            SELECT
                r.uuid AS routine_uuid,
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
                mwp.max_progress AS progress_duration,
                w.created_at AS workout_created_at,
                w.duration AS workout_duration,
                w.thumbnail AS workout_thumbnail,
                w.equipments AS workout_equipments,
                w.body_parts AS workout_body_parts,
                w.performances AS workout_performances,
                w.is_done AS workout_is_done,
                w.body_part_region as workout_body_part_region,
                dsr.root_uuid
            FROM daily_selected_routines dsr
            JOIN routines r ON r.uuid = dsr.uuid
            JOIN workouts w ON w.routine_id = r.uuid
                AND w.user_id = :user_id
                AND w.tenant_id = :tenant_id
            JOIN max_workout_progress mwp ON mwp.routine_id = r.uuid
                AND mwp.uuid_wrs = w.uuid_wrs
            order by r.created_at desc, w.created_at asc
        )
        (
            SELECT * FROM routine_workout_data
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
                   w.body_part_region as workout_body_part_region,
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
