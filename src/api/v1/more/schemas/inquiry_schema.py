from datetime import datetime
from typing import Optional

from src.core.commons.camel_case_model import CamelCaseModel


class InquiryDetail(CamelCaseModel):
    id: str
    inquiry_number: str
    state: str
    status: str
    question: str
    answer: str
    response_at: Optional[datetime] = None
    create_at: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class CreateInquiry(CamelCaseModel):
    question: str


class UpdateStatusInquiry(CamelCaseModel):
    status: str
