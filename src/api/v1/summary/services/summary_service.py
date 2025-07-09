from collections import Counter
from datetime import date, timedelta
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.history.services import parse_json_list
from src.api.v1.summary.schemas.summary_schema import RadarData
from src.api.v1.summary.services import CORE_ATTRIBUTE_NAMES
from src.api.v1.workout.schemas.routine_schema import PerformanceWorkoutItem
from src.core.models.models import WorkoutModel


def get_radar_data(start_date: date, end_date: date, user: CurrentUser, db: Session) -> List[RadarData]:

    performances = (
        db.execute(
            select(WorkoutModel.performances).where(
                WorkoutModel.user_id == user.user_id,
                WorkoutModel.tenant_id == user.tenant.id,
                WorkoutModel.is_done.is_(True),
                WorkoutModel.performances.is_not(None),
                WorkoutModel.performances != "",
                WorkoutModel.updated_at >= start_date,
                WorkoutModel.updated_at < end_date + timedelta(days=1),
            )
        )
        .scalars()
        .all()
    )

    flat_items: List[PerformanceWorkoutItem] = []

    for item in performances:
        flat_items.extend(parse_json_list(item, PerformanceWorkoutItem))

    radars_data: List[RadarData] = []
    if not flat_items:
        radars_data.extend(RadarData(name=name, score=0, workout_count=0) for name in CORE_ATTRIBUTE_NAMES)
        return radars_data

    id_counter = Counter()
    name_map: dict[str, str] = {}
    for item in flat_items:
        id_counter[item.id] += 1
        name_map[item.id] = item.name

    max_count = max(id_counter.values())

    for item_id, item_count in id_counter.items():
        score = int(item_count / max_count * 100) if max_count > 0 else 0
        radars_data.append(RadarData(name=name_map[item_id], score=score, workout_count=item_count))

    for name in list(set(CORE_ATTRIBUTE_NAMES).symmetric_difference(set(name_map.values()))):
        radars_data.append(RadarData(name=name, score=0, workout_count=0))

    radars_data.sort(key=lambda x: CORE_ATTRIBUTE_NAMES.index(x.name))
    return radars_data
