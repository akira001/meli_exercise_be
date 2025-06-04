from src.core.commons.camel_case_model import CamelCaseModel


class BasicInformation(CamelCaseModel):
    name: str
    birth_year: int
    gender: str
    height: float
    weight: float
