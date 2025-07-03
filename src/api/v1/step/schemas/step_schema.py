from datetime import datetime

from src.core.commons.camel_case_model import CamelCaseModel


class StepInfo(CamelCaseModel):
    start_at: datetime
    end_at: datetime
    step_count: int
    step_duration: int
