from src.core.commons.camel_case_model import CamelCaseModel


class UserFaqItem(CamelCaseModel):
    id: str
    position: int
    category: str
    question: str
    answer: str
