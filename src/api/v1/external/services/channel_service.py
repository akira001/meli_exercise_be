from datetime import date
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentRole, CurrentTenant, CurrentUser
from src.api.v1.cms.service.member.services import member_setting_service
from src.api.v1.external.schemas.channel_schema import (
    ChannelMemberDetail,
    MemberRadarData,
    MemberSurgeryItem,
)
from src.api.v1.summary.schemas.summary_schema import (
    BloodPressureChartData,
    BloodSugarChartData,
    BMIChartData,
    BodyScoreData,
    StepRecordChartData,
)
from src.api.v1.summary.services import summary_service
from src.core.commons.error_message_commons import USER_NOT_FOUND
from src.core.database import get_db_session
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import UserTenantModel


def get_channel_member_detail(channel_id: str, user_id: str) -> ChannelMemberDetail:
    db = get_db_session()
    member_detail = member_setting_service.get_member_by_id(user_id, channel_id, None, db)

    surgeries = []
    for item in member_detail.surgeries:
        surgeries.append(
            MemberSurgeryItem(
                id=item.id,
                name=item.name,
                occurrence_date=item.occurrence_date,
                created_at=item.create_at,
            )
        )

    result = ChannelMemberDetail(
        user_id=member_detail.user_id,
        belong_id=member_detail.belong_id,
        gender=member_detail.gender,
        join_via=member_detail.join_via,
        name=member_detail.name,
        date_of_birth=member_detail.date_of_birth,
        status=member_detail.status,
        surgeries=surgeries,
        phone=member_detail.phone,
        created_at=member_detail.created_at,
        height=member_detail.bmi_data.current_height,
        weight=member_detail.bmi_data.current_weight,
    )
    db.close()
    return result


def get_channel_member_body_score(channel_id: str, member_id: str) -> BodyScoreData:
    db = get_db_session()
    current_member = create_current_member(member_id, channel_id, db)
    body_score = summary_service.get_body_score(current_member, db, None)
    db.close()
    return body_score


def get_channel_member_step_record_chart(channel_id: str, member_id: str) -> List[StepRecordChartData]:
    db = get_db_session()
    current_member = create_current_member(member_id, channel_id, db)
    step_record = summary_service.get_step_record_chart(current_member, db, None)
    db.close()
    return step_record


def get_channel_member_blood_sugar_chart(channel_id: str, member_id: str) -> BloodSugarChartData:
    db = get_db_session()
    current_member = create_current_member(member_id, channel_id, db)
    blood_sugar = summary_service.get_blood_sugar_chart(current_member, db, None)
    db.close()
    return blood_sugar


def get_channel_member_blood_pressure_chart(channel_id: str, member_id: str) -> BloodPressureChartData:
    db = get_db_session()
    current_member = create_current_member(member_id, channel_id, db)
    blood_pressure = summary_service.get_blood_pressure_chart(current_member, db, None)
    db.close()
    return blood_pressure


def get_channel_member_bmi_chart(channel_id: str, member_id: str) -> BMIChartData:
    db = get_db_session()
    current_member = create_current_member(member_id, channel_id, db)
    bmi_chart = summary_service.get_bmi_chart(current_member, db, None)
    db.close()
    return bmi_chart


def get_channel_member_radar_chart(channel_id: str, member_id: str, start_date: date, end_date: date) -> List[MemberRadarData]:
    db = get_db_session()
    current_member = create_current_member(member_id, channel_id, db)
    radar_chart = summary_service.get_radar_data(start_date, end_date, current_member, db, None)
    results = []
    for item in radar_chart:
        results.append(
            MemberRadarData(
                name=item.name,
                name_en=item.name_en,
                score=item.score,
                workout_score=item.workout_count,
            )
        )
    db.close()
    return results


def create_current_member(user_id: str, tenant_id: str, db: Session) -> CurrentUser:
    user_tenant = db.execute(
        select(UserTenantModel).where(
            UserTenantModel.user_id == user_id,
            UserTenantModel.tenant_id == tenant_id,
        )
    ).scalar_one_or_none()
    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)
    role = user_tenant.role
    user = user_tenant.user
    tenant = user_tenant.tenant

    return CurrentUser(
        user_id=user_id,
        phone=user.phone,
        tenant=CurrentTenant(
            id=tenant_id,
            name=tenant.name,
        ),
        role=CurrentRole(
            id=role.id,
            name=role.name,
        ),
    )
