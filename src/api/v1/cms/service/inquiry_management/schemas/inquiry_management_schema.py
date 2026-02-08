from datetime import date, datetime
from typing import List, Optional

from pydantic import Field, model_validator

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import UTC_FORMAT
from src.core.enums.enums import InquirySearchType


class InquiryFilterParams(CamelCaseModel):
    from_date: Optional[date] = None
    to_date: Optional[date] = None
    search_type: Optional[InquirySearchType] = None
    search_value: Optional[str] = None
    state: Optional[str] = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)
    is_display_list: bool = True

    @model_validator(mode="after")
    def check_date_pair(self):
        if (self.from_date and not self.to_date) or (self.to_date and not self.from_date):
            raise ValueError("Both 'from_date' and 'to_date' must be provided together.")
        return self


class InquiryItem(CamelCaseModel):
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
    user_id: str
    belong_id: str

    class Config:
        json_encoders = {datetime: lambda v: v.strftime(UTC_FORMAT)}


class InquiryReply(CamelCaseModel):
    answer: str


class InquiryData(CamelCaseModel):
    count_pending: int
    count_completed: int
    inquiries: List[InquiryItem] = Field(default_factory=list)
