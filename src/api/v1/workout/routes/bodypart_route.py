from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.workout.schemas.body_part_schema import UpdateWorkoutDuration
from src.api.v1.workout.services import body_part_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import (
    BODY_PART,
    EXERCISE,
    REGION,
    UPDATE_DURATION,
    V1,
)
from src.core.constants.path_variable_constants import BODY_PART_ID, REGION_NAME
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + BODY_PART, tags=["workout"])


@router.get(REGION, response_model=CommonResponse)
def get_body_part_region(
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=body_part_service.get_body_part_region(current_user, db),
        success=True,
    )


@router.get(REGION + REGION_NAME, response_model=CommonResponse)
def get_workout_by_body_part_region(
    region: str = Path(alias="region"),
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=body_part_service.get_workout_by_body_part_region(region, current_user, db),
        success=True,
    )


@router.put(UPDATE_DURATION, response_model=CommonResponse)
def update_workout_duration(
    request: UpdateWorkoutDuration,
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=body_part_service.update_workout_duration(request, current_user, db),
        success=True,
    )


@router.get(BODY_PART_ID, response_model=CommonResponse)
def get_body_part_by_id(
    body_part_id: str = Path(alias="bodyPartId"),
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=body_part_service.get_body_part_by_id(body_part_id, current_user, db),
        success=True,
    )


@router.get("", response_model=CommonResponse)
def get_body_part(
    name: str = Query(default="", strict=False),
    page: int = Query(default=1),
    limit: int = Query(default=50),
    order_by: str = Query(default="name", alias="orderBy"),
    sort: str = Query(default="desc"),
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=body_part_service.get_body_part(
            {
                "name": name,
                "page": page,
                "limit": limit,
                "orderBy": order_by,
                "sort": sort,
            },
            current_user,
            db,
        ),
        success=True,
    )
