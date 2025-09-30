from datetime import date, datetime

from src.core.commons.camel_case_model import CamelCaseModel


class StepInfo(CamelCaseModel):
    start_at: datetime
    end_at: datetime
    step_count: int
    step_duration: int


class StepInfoDaily(CamelCaseModel):
    start_date: date
    total_steps: int
    total_time: int
