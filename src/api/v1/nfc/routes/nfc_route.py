from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.nfc.services import nfc_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import NFC
from src.core.database import get_db

router = APIRouter(prefix=NFC, tags=["nfc"])


@router.post("/{room_id}/{user_id}", response_model=CommonResponse)
def create_nfc_room(room_id: str, user_id: str, db: Session = Depends(get_db)):
    data = nfc_service.create_nfc_room(room_id, user_id, db)
    return CommonResponse(
        message=Message(code=status.HTTP_201_CREATED),
        data=data,
        success=True,
    )


@router.get("/{room_id}/session", response_model=CommonResponse)
def get_nfc_session(room_id: str, db: Session = Depends(get_db)):
    data = nfc_service.get_nfc_session(room_id, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=data,
        success=True,
    )


@router.get("/session/{session_id}", response_model=CommonResponse)
def get_nfc_patient_by_session(session_id: str, db: Session = Depends(get_db)):
    data = nfc_service.get_nfc_room_data(session_id, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=data,
        success=True,
    )


@router.get("/patient/{user_id}", response_model=CommonResponse)
def get_nfc_patient_by_user(user_id: str, db: Session = Depends(get_db)):
    data = nfc_service.get_patient_data(user_id, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=data,
        success=True,
    )


@router.get("/{room_id}/history", response_model=CommonResponse)
def get_nfc_room_history(
    room_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    cursor: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    data = nfc_service.get_nfc_room_history(room_id, db, limit=limit, cursor=cursor)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=data,
        success=True,
    )
