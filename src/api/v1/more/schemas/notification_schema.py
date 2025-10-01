from datetime import datetime
from typing import Optional

from src.api.v1.cms.service.notices.schemas.notices_schema import RepresentativeImage
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import UTC_FORMAT


class NotificationItem(CamelCaseModel):
    id: str
    notice_type: str
    status: str
    title: str
    content: str
    content_type: str
    representative_image: Optional[RepresentativeImage] = None
    posting_start_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.strftime(UTC_FORMAT)}


class UpdateStatusNotification(CamelCaseModel):
    status: str
