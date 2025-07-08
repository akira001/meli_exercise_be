from src.core.commons.camel_case_model import CamelCaseModel


class RadarData(CamelCaseModel):
    name: str
    score: int
    workout_count: int
