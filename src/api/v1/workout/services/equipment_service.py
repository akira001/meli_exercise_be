from typing import List

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.equipment_schema import EquipmentDetail, EquipmentItem
from src.wrs.api import equipment as external_service


def get_equipments(
    params: dict, current_user: CurrentUser, db: Session
) -> List[EquipmentItem]:
    equipments: List[EquipmentItem] = external_service.get_equipments(params)
    return equipments


def get_equipment_by_id(
    equipment_id: str, current_user: CurrentUser, db: Session
) -> list[EquipmentDetail]:
    equipments: List[EquipmentDetail] = external_service.get_equipment_by_id(
        equipment_id
    )
    return equipments
