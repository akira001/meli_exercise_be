from datetime import date

from fastapi import APIRouter, Path, Query
from starlette import status

from src.api.v1.external.services import channel_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import (
    BLOOD_PRESSURE_CHART,
    BLOOD_SUGAR_CHART,
    BMI_CHART,
    BODY_SCORE,
    CHANNELS,
    HISTORY,
    MEMBERS,
    RADAR_CHART,
    STEP_RECORD_CHART,
)
from src.core.constants.path_variable_constants import CHANNEL_ID, MEMBER_ID

router = APIRouter(prefix=CHANNELS, tags=["external"])


@router.get(CHANNEL_ID + MEMBERS + MEMBER_ID + BODY_SCORE + HISTORY, response_model=CommonResponse)
def get_channel_member_body_score(
    channel_id: str = Path(alias="channelId"),
    member_id: str = Path(alias="memberId"),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=channel_service.get_channel_member_body_score(channel_id, member_id),
        success=True,
    )


@router.get(CHANNEL_ID + MEMBERS + MEMBER_ID + STEP_RECORD_CHART + HISTORY, response_model=CommonResponse)
def get_channel_member_step_record_chart(
    channel_id: str = Path(alias="channelId"),
    member_id: str = Path(alias="memberId"),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=channel_service.get_channel_member_step_record_chart(channel_id, member_id),
        success=True,
    )


@router.get(CHANNEL_ID + MEMBERS + MEMBER_ID + BLOOD_SUGAR_CHART + HISTORY, response_model=CommonResponse)
def get_channel_member_blood_sugar_chart(
    channel_id: str = Path(alias="channelId"),
    member_id: str = Path(alias="memberId"),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=channel_service.get_channel_member_blood_sugar_chart(channel_id, member_id),
        success=True,
    )


@router.get(CHANNEL_ID + MEMBERS + MEMBER_ID + BLOOD_PRESSURE_CHART + HISTORY, response_model=CommonResponse)
def get_channel_member_blood_pressure_chart(
    channel_id: str = Path(alias="channelId"),
    member_id: str = Path(alias="memberId"),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=channel_service.get_channel_member_blood_pressure_chart(channel_id, member_id),
        success=True,
    )


@router.get(CHANNEL_ID + MEMBERS + MEMBER_ID + BMI_CHART + HISTORY, response_model=CommonResponse)
def get_channel_member_bmi_chart(
    channel_id: str = Path(alias="channelId"),
    member_id: str = Path(alias="memberId"),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=channel_service.get_channel_member_bmi_chart(channel_id, member_id),
        success=True,
    )


@router.get(CHANNEL_ID + MEMBERS + MEMBER_ID + RADAR_CHART + HISTORY, response_model=CommonResponse)
def get_channel_member_radar_chart(
    channel_id: str = Path(alias="channelId"),
    member_id: str = Path(alias="memberId"),
    start_date: date = Query(alias="startDate"),
    end_date: date = Query(alias="endDate"),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=channel_service.get_channel_member_radar_chart(channel_id, member_id, start_date, end_date),
        success=True,
    )


@router.get(CHANNEL_ID + MEMBERS + MEMBER_ID, response_model=CommonResponse)
def get_channel_member_detail(
    channel_id: str = Path(alias="channelId"),
    member_id: str = Path(alias="memberId"),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=channel_service.get_channel_member_detail(channel_id, member_id),
        success=True,
    )
