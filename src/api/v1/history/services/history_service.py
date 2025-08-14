from collections import defaultdict
from datetime import date, timedelta
from typing import List

from sqlalchemy import func, join, literal, select, union_all
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.history.schemas.history_schema import (
    MyHistory,
    RoutineHistory,
    WorkoutBodyPartHistory,
)
from src.api.v1.history.services import (
    ROUTINE_FIELDS,
    WORKOUT_FIELDS,
    init_user_uuid,
    map_row_to_dict,
    parse_json_list,
    routine_field_map,
    to_datetime_utc,
    workout_field_map,
)
from src.api.v1.workout.schemas.routine_schema import (
    BodyPartWorkoutItem,
    EquipmentWorkoutItem,
    PerformanceWorkoutItem,
)
from src.core.models.models import RoutineModel, WorkoutModel


def get_history_workout(start_date: date, end_date: date, user: CurrentUser, db: Session) -> MyHistory:
    user_uuid = init_user_uuid(user, db)

    if user_uuid is None:
        return MyHistory(
            workouts=[],
            routines=[],
        )

    if end_date is None:
        end_date = start_date

    combined_stmt = union_all(
        routine_workout_stmt(user, start_date, end_date),
        orphan_workout_stmt(user, start_date, end_date),
    )

    results = db.execute(combined_stmt).all()

    routine_workouts = []
    orphan_workouts = []

    for row in results:
        workout_data: dict = map_row_to_dict(row, WORKOUT_FIELDS)
        if row.routine_uuid is None:
            orphan_workouts.append(workout_data)
        else:
            routine_data: dict = map_row_to_dict(row, ROUTINE_FIELDS)
            routine_workouts.append(
                {
                    **routine_data,
                    **workout_data,
                }
            )

    return MyHistory(
        workouts=get_orphan_workout_history(orphan_workouts),
        routines=get_routine_workout_history(routine_workouts),
    )


def get_orphan_workout_history(orphan_workouts):
    orphan_history = []
    for item in orphan_workouts:
        performances = parse_json_list(item[workout_field_map[WorkoutModel.performances]], PerformanceWorkoutItem)

        equipments = parse_json_list(item[workout_field_map[WorkoutModel.equipments]], EquipmentWorkoutItem)

        body_parts = parse_json_list(item[workout_field_map[WorkoutModel.body_parts]], BodyPartWorkoutItem)

        orphan_history.append(
            WorkoutBodyPartHistory(
                id=item[workout_field_map[WorkoutModel.uuid_wrs]],
                progress_duration=item[workout_field_map[WorkoutModel.progress_duration]],
                updated_at=(
                    to_datetime_utc(item[workout_field_map[WorkoutModel.updated_at]])
                    if item[workout_field_map[WorkoutModel.updated_at]]
                    else None
                ),
                duration=item[workout_field_map[WorkoutModel.duration]] if item[workout_field_map[WorkoutModel.duration]] else 0,
                thumbnail=item[workout_field_map[WorkoutModel.thumbnail]] or "",
                performances=[performance.name for performance in performances],
                equipments=[equipment.name for equipment in equipments],
                body_parts=[body_part.name for body_part in body_parts],
            )
        )

    return orphan_history


def get_routine_workout_history(routine_workouts):
    grouped = defaultdict(list)
    routine_history: List[RoutineHistory] = []
    for row in routine_workouts:
        routine_uuid = row[routine_field_map[RoutineModel.uuid]]
        grouped[routine_uuid].append(row)

    for (routine_uuid), items in grouped.items():
        workouts = [
            {
                "id": row[workout_field_map[WorkoutModel.uuid_wrs]],
                "progress_duration": row[workout_field_map[WorkoutModel.progress_duration]],
                "updated_at": (
                    to_datetime_utc(row[workout_field_map[WorkoutModel.updated_at]])
                    if row[workout_field_map[WorkoutModel.updated_at]]
                    else None
                ),
            }
            for row in items
        ]

        routine_item = items[0]
        routine = {
            "id": routine_uuid,
            "performances": routine_item[routine_field_map[RoutineModel.performances]],
            "body_parts": routine_item[routine_field_map[RoutineModel.body_parts]],
            "equipments": routine_item[routine_field_map[RoutineModel.equipments]],
            "thumbnail": routine_item[routine_field_map[RoutineModel.thumbnail]] or "",
            "duration": (
                routine_item[routine_field_map[RoutineModel.duration]]
                if routine_item[routine_field_map[RoutineModel.duration]]
                else 0
            ),
            "updated_at": (
                to_datetime_utc(routine_item[routine_field_map[RoutineModel.updated_at]])
                if routine_item[workout_field_map[WorkoutModel.updated_at]]
                else None
            ),
            "workouts": workouts,
        }
        routine_history.append(RoutineHistory(**routine))

    return routine_history


def routine_workout_stmt(user, start_date, end_date):
    routine_roots = (
        select(
            RoutineModel.uuid,
            RoutineModel.routine_ref_uuid,
            RoutineModel.uuid.label("root_uuid"),
            RoutineModel.tenant_id,
            RoutineModel.user_id,
        )
        .where(
            RoutineModel.routine_ref_uuid.is_(None),
            RoutineModel.tenant_id == user.tenant.id,
            RoutineModel.user_id == user.user_id,
        )
        .cte(name="routine_roots", recursive=True)
    )

    routine_roots_recursive = (
        select(
            RoutineModel.uuid,
            RoutineModel.routine_ref_uuid,
            routine_roots.c.root_uuid,
            RoutineModel.tenant_id,
            RoutineModel.user_id,
        )
        .select_from(
            join(
                RoutineModel,
                routine_roots,
                (RoutineModel.routine_ref_uuid == routine_roots.c.uuid)
                & (RoutineModel.tenant_id == routine_roots.c.tenant_id)
                & (RoutineModel.user_id == routine_roots.c.user_id),
            )
        )
        .where(RoutineModel.tenant_id == user.tenant.id, RoutineModel.user_id == user.user_id)
    )

    routine_roots = routine_roots.union_all(routine_roots_recursive)

    ranked_routines = (
        select(
            RoutineModel.uuid,
            routine_roots.c.root_uuid,
            func.row_number()
            .over(
                partition_by=[func.date(RoutineModel.updated_at), routine_roots.c.root_uuid],
                order_by=RoutineModel.updated_at.desc(),
            )
            .label("rn"),
        )
        .select_from(join(RoutineModel, routine_roots, RoutineModel.uuid == routine_roots.c.uuid))
        .where(
            RoutineModel.user_id == user.user_id,
            RoutineModel.tenant_id == user.tenant.id,
            RoutineModel.updated_at.is_not(None),
            RoutineModel.updated_at >= start_date,
            RoutineModel.updated_at < end_date + timedelta(days=1),
        )
    ).cte("ranked_routines")

    distinct_routines = (
        select(
            ranked_routines.c.uuid,
            ranked_routines.c.root_uuid,
        ).where(ranked_routines.c.rn == 1)
    ).cte("distinct_routines")

    routine_with_workout_stmt = (
        select(
            *[field.label(label) for field, label in ROUTINE_FIELDS],
            *[getattr(WorkoutModel, field.name).label(label) for field, label in WORKOUT_FIELDS],
            distinct_routines.c.root_uuid,
        )
        .select_from(
            join(
                join(RoutineModel, distinct_routines, RoutineModel.uuid == distinct_routines.c.uuid),
                WorkoutModel,
                (WorkoutModel.user_id == RoutineModel.user_id)
                & (WorkoutModel.tenant_id == RoutineModel.tenant_id)
                & (WorkoutModel.routine_id == RoutineModel.uuid),
            )
        )
        .order_by(RoutineModel.updated_at.desc(), WorkoutModel.updated_at.desc())
    )

    return routine_with_workout_stmt


def orphan_workout_stmt(user, start_date, end_date):
    orphan_stmt = (
        select(
            *[literal(None).label(label) for _, label in ROUTINE_FIELDS],
            *[getattr(WorkoutModel, field.name).label(label) for field, label in WORKOUT_FIELDS],
            literal(None).label("root_uuid"),
        )
        .where(
            WorkoutModel.user_id == user.user_id,
            WorkoutModel.tenant_id == user.tenant.id,
            WorkoutModel.routine_id.is_(None),
            WorkoutModel.progress_duration.is_not(None),
            WorkoutModel.updated_at >= start_date,
            WorkoutModel.updated_at < end_date + timedelta(days=1),
        )
        .distinct(func.date(WorkoutModel.updated_at), WorkoutModel.uuid_wrs)
        .order_by(func.date(WorkoutModel.updated_at), WorkoutModel.uuid_wrs, WorkoutModel.updated_at.desc())
    )
    return orphan_stmt
