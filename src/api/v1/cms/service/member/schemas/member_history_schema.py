from datetime import date, datetime
from typing import List, Optional

from pydantic import Field

from src.core.commons.camel_case_model import CamelCaseModel


class ActivityFilterParams(CamelCaseModel):
    belong_id: str
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)


class MemberHealthHistory(CamelCaseModel):
    division: str
    type: str
    value: float
    created_at: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class MemberWorkoutHistory(CamelCaseModel):
    division: str
    type: str
    information: Optional[List[str]] = None
    combinations: int
    total_duration: int
    progress_duration: int
    progress_rate: float
    feedback: str
    feedback_reason: str
    update_at: Optional[datetime] = None

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class MemberSummaryFilter(CamelCaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    belong_id: str


class MemberInfoHistory(CamelCaseModel):
    id: str
    belong_id: str
    role: Optional[str] = None


class MemberAccessLog(CamelCaseModel):
    country_code: str
    time_zone: str
    start_at: datetime
    spending_time: int

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class MemberInquiry(CamelCaseModel):
    id: str
    inquiry_number: str
    question: str
    answer: str
    state: str
    status: str
    waiting_time: int
    created_at: datetime
    response_at: Optional[datetime] = None
    pic_name: str
    user_name: str
    user_phone: str

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class CreateInquiryReply(CamelCaseModel):
    answer: str
