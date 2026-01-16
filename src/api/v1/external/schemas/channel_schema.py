from datetime import date, datetime
from typing import List, Optional

from pydantic import Field

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import UTC_FORMAT


class MemberSurgeryItem(CamelCaseModel):
    id: Optional[str] = None
    name: str
    occurrence_date: Optional[date] = None
    created_at: Optional[datetime] = None

    class Config:
        json_encoders = {datetime: lambda v: v.strftime(UTC_FORMAT)}


class MemberRadarData(CamelCaseModel):
    name: str
    name_en: Optional[str] = None
    score: float
    workout_score: float


class ChannelMemberDetail(CamelCaseModel):
    user_id: str
    belong_id: str
    name: str
    phone: str = ""
    gender: str
    weight: Optional[float] = None
    height: Optional[float] = None
    date_of_birth: Optional[date] = None
    join_via: str = ""
    surgeries: List[MemberSurgeryItem] = Field(default_factory=list)
    created_at: datetime
    status: str

    class Config:
        json_encoders = {datetime: lambda v: v.strftime(UTC_FORMAT)}
