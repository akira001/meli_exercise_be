from src.core.commons.camel_case_model import CamelCaseModel
from src.core.enums.enums import Gender


class BasicInformation(CamelCaseModel):
    name: str
    birth_year: int
    gender: Gender
    height: float
    weight: float
