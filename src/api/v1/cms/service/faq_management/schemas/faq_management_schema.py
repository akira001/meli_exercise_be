from datetime import date, datetime
from typing import List, Optional

from pydantic import Field, model_validator

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import UTC_FORMAT
from src.core.enums.enums import FaqSearchType


class FaqFilterParams(CamelCaseModel):
    from_date: Optional[date] = None
    to_date: Optional[date] = None
    search_type: Optional[FaqSearchType] = None
    search_value: Optional[str] = None
    status: Optional[bool] = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def check_date_pair(self):
        if (self.from_date and not self.to_date) or (self.to_date and not self.from_date):
            raise ValueError("Both 'from_date' and 'to_date' must be provided together.")
        return self


class FaqItem(CamelCaseModel):
    id: str
    position: int
    category: str
    question: str
    answer: str
    status: bool
    updated_at: datetime
    pic_name: str

    class Config:
        json_encoders = {datetime: lambda v: v.strftime(UTC_FORMAT)}


class CreateFaqItem(CamelCaseModel):
    category: str
    question: str
    answer: str
    is_displayed: bool


class FaqData(CamelCaseModel):
    count_display: int
    count_not_display: int
    notices: List[FaqItem] = Field(default_factory=list)


class UpdateStatusFaq(CamelCaseModel):
    is_displayed: bool


class FaqPosition(CamelCaseModel):
    id: str
    position: int


class UpdateFaqPositions(CamelCaseModel):
    faq_positions: List[FaqPosition] = Field(default_factory=list)
