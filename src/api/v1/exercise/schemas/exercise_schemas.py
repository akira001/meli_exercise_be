from pydantic import BaseModel


class BasicInformation(BaseModel):
    name: str
    birth_year: int
    gender: str
    height: float
    weight: float
