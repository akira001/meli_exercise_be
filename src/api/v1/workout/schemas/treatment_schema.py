from typing import Optional

from src.core.commons.camel_case_model import CamelCaseModel


class Treatment(CamelCaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    nameEn: Optional[str] = None
