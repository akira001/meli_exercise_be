from datetime import date, datetime
from typing import List, Optional

from pydantic import Field, model_validator

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import UTC_FORMAT
from src.core.enums.enums import NoticeSearchType


class CreateNotice(CamelCaseModel):
    notice_type: str
    posting_start_at: datetime
    posting_end_at: datetime
    is_pushed: bool
    status: str
    title: str
    content: str
    content_type: str
    is_displayed: bool
    is_publish_representative_image: bool


class RepresentativeImage(CamelCaseModel):
    url: str
    size: int
    name: str


class NoticeItem(CamelCaseModel):
    id: str
    notice_type: str
    posting_start_at: Optional[datetime] = None
    posting_end_at: Optional[datetime] = None
    title: str
    content: str
    content_type: str
    pic: str
    is_pushed: bool
    is_displayed: bool
    is_publish_representative_image: bool
    representative_image: Optional[RepresentativeImage] = None
    status: str
    created_at: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.strftime(UTC_FORMAT)}


class NoticeData(CamelCaseModel):
    count_pending: int
    count_display: int
    count_not_display: int
    notices: List[NoticeItem] = Field(default_factory=list)


class NoticeFilterParams(CamelCaseModel):
    from_date: Optional[date] = None
    to_date: Optional[date] = None
    search_type: Optional[NoticeSearchType] = None
    search_value: Optional[str] = None
    status: Optional[str] = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)

    @model_validator(mode="after")
    def check_date_pair(self):
        if (self.from_date and not self.to_date) or (self.to_date and not self.from_date):
            raise ValueError("Both 'from_date' and 'to_date' must be provided together.")
        return self


class UpdateNotice(CamelCaseModel):
    notice_type: str
    posting_start_at: datetime
    posting_end_at: datetime
    is_pushed: bool
    status: str
    title: str
    content: str
    content_type: str
    is_displayed: bool
    is_publish_representative_image: bool
    is_delete_representative_image: bool
    is_resend_now: bool = False


class UpdateStatusNotice(CamelCaseModel):
    status: str
