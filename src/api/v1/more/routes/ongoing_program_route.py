from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.more.services import ongoing_program_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, MORE, ONGOING_PROGRAM, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + MORE, tags=["more"])


@router.get(ONGOING_PROGRAM, response_model=CommonResponse)
def get_ongoing_program(
    current_user=Depends(require_permission(Feature.ONGOING_PROGRAM.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=ongoing_program_service.get_ongoing_program(current_user, db),
        success=True,
    )
