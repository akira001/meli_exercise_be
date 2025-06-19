from datetime import date

from pydantic import field_validator

from src.api.v1.exercise.schemas import date_parser
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.enums.enums import Gender


class BasicInformation(CamelCaseModel):
    name: str
    date_of_birth: date
    gender: Gender
    height: float
    weight: float

    @field_validator("date_of_birth", mode="before")
    def validate_date(cls, value):
        return date_parser(value)
