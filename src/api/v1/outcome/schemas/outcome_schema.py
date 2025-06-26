from datetime import datetime

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.enums.enums import DifficultyLevel


class WorkoutOutcome(CamelCaseModel):
    workout_id: str
    activity_realm: str = "workout"
    start_at: datetime
    end_at: datetime
    progress: int


class FeedbackOutcome(CamelCaseModel):
    start_at: datetime
    difficulty_level: DifficultyLevel
