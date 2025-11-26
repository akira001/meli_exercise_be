from collections import defaultdict
from datetime import date
from typing import List

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.history.repository.history_repository import get_history_record
from src.api.v1.history.schemas.history_schema import (
    MyHistory,
    RoutineHistory,
    WorkoutBodyPartHistory,
)
from src.api.v1.history.services import (
    init_user_uuid,
    parse_json_list,
    routine_field_map,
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

    results = get_history_record(start_date, end_date, user, db)

    routine_workouts = []
    orphan_workouts = []

    for row in results:
        workout_data = {
            workout_field_map[WorkoutModel.uuid_wrs]: row.workout_uuid_wrs,
            workout_field_map[WorkoutModel.progress_duration]: row.progress_duration,
            workout_field_map[WorkoutModel.created_at]: row.workout_created_at,
            workout_field_map[WorkoutModel.duration]: row.workout_duration,
            workout_field_map[WorkoutModel.thumbnail]: row.workout_thumbnail,
            workout_field_map[WorkoutModel.equipments]: row.workout_equipments,
            workout_field_map[WorkoutModel.body_parts]: row.workout_body_parts,
            workout_field_map[WorkoutModel.performances]: row.workout_performances,
            workout_field_map[WorkoutModel.is_done]: row.workout_is_done,
            workout_field_map[WorkoutModel.body_part_region]: row.workout_body_part_region,
        }

        if row.routine_uuid is None:
            orphan_workouts.append(workout_data)
        else:
            routine_data = {
                routine_field_map[RoutineModel.uuid]: row.routine_uuid,
                routine_field_map[RoutineModel.uuid_wrs]: row.routine_uuid_wrs,
                routine_field_map[RoutineModel.updated_at]: row.routine_updated_at,
                routine_field_map[RoutineModel.thumbnail]: row.routine_thumbnail,
                routine_field_map[RoutineModel.duration]: row.routine_duration,
                routine_field_map[RoutineModel.body_parts]: row.routine_body_parts,
                routine_field_map[RoutineModel.equipments]: row.routine_equipments,
                routine_field_map[RoutineModel.performances]: row.routine_performances,
                routine_field_map[RoutineModel.created_at]: row.routine_created_at,
                routine_field_map[RoutineModel.division_type]: row.routine_division_type,
            }
            routine_workouts.append({**routine_data, **workout_data})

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
                updated_at=item[workout_field_map[WorkoutModel.created_at]] or None,
                duration=item[workout_field_map[WorkoutModel.duration]] if item[workout_field_map[WorkoutModel.duration]] else 0,
                thumbnail=item[workout_field_map[WorkoutModel.thumbnail]] or "",
                performances=performances,
                equipments=equipments,
                body_parts=body_parts,
                is_done=item[workout_field_map[WorkoutModel.is_done]] or False,
                body_part_region=item[workout_field_map[WorkoutModel.body_part_region]] or "",
            )
        )
    return orphan_history


def get_routine_workout_history(routine_workouts):
    grouped = defaultdict(list)
    routine_history: List[RoutineHistory] = []

    for row in routine_workouts:
        routine_uuid = row[routine_field_map[RoutineModel.uuid]]
        grouped[routine_uuid].append(row)

    for routine_uuid, items in grouped.items():
        workouts = [
            {
                "id": row[workout_field_map[WorkoutModel.uuid_wrs]],
                "progress_duration": row[workout_field_map[WorkoutModel.progress_duration]],
                "updated_at": row[workout_field_map[WorkoutModel.created_at]] or None,
                "performances": parse_json_list(row[workout_field_map[WorkoutModel.performances]], PerformanceWorkoutItem),
                "body_parts": parse_json_list(row[workout_field_map[WorkoutModel.body_parts]], BodyPartWorkoutItem),
                "equipments": parse_json_list(row[workout_field_map[WorkoutModel.equipments]], EquipmentWorkoutItem),
                "is_done": row[workout_field_map[WorkoutModel.is_done]] or False,
            }
            for row in items
        ]

        routine_item = items[0]
        performances = (
            routine_item[routine_field_map[RoutineModel.performances]].split(",")
            if routine_item[routine_field_map[RoutineModel.performances]]
            else []
        )
        equipments = (
            routine_item[routine_field_map[RoutineModel.equipments]].split(",")
            if routine_item[routine_field_map[RoutineModel.equipments]]
            else []
        )
        body_parts = (
            routine_item[routine_field_map[RoutineModel.body_parts]].split(",")
            if routine_item[routine_field_map[RoutineModel.body_parts]]
            else []
        )

        routine = {
            "id": routine_uuid,
            "id_wrs": routine_item[routine_field_map[RoutineModel.uuid_wrs]] or "",
            "performances": performances,
            "body_parts": body_parts,
            "equipments": equipments,
            "thumbnail": routine_item[routine_field_map[RoutineModel.thumbnail]] or "",
            "duration": (
                routine_item[routine_field_map[RoutineModel.duration]]
                if routine_item[routine_field_map[RoutineModel.duration]]
                else 0
            ),
            "updated_at": routine_item[routine_field_map[RoutineModel.created_at]] or None,
            "division_type": routine_item[routine_field_map[RoutineModel.division_type]] or "",
            "workouts": workouts,
        }
        routine_history.append(RoutineHistory(**routine))

    return routine_history
