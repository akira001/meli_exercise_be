import calendar
from datetime import datetime, timezone
from typing import List, Optional

from src.core.enums.enums import BMIStatus

CORE_ATTRIBUTE_NAMES = [
    "밸런스",  # Balance
    "지구력",  # Endurance
    "근력",  # Strength
    "가동성",  # Mobility
    "유연성",  # Flexibility
]

BMI_THRESHOLDS = {
    30.0: BMIStatus.SEVERE_OBESITY,
    25.0: BMIStatus.OBESITY,
    23.0: BMIStatus.OVERWEIGHT,
    18.5: BMIStatus.NORMAL,
    float("-inf"): BMIStatus.UNDERWEIGHT,
}


TKRA_PROTOCOL = {
    "treatment_id": "26d8ca91-6f48-4101-845e-ed9b1782a71b",
    "name": "무릎 인공관절 치환술",
    "name_en": "Total Knee Arthroplasty, TKA",
    "duration_days": 144,
}


def calculate_bmi(weight: Optional[float], height: Optional[float]) -> float:
    if weight is None or height is None or weight == 0 or height == 0:
        return 0.0
    return round((weight / (height * height)) * 10000, 2)


def get_bmi_status(weight: Optional[float], height: Optional[float]):
    if weight is None or height is None or weight == 0 or height == 0:
        return BMIStatus.NOT_ENTERED
    bmi = calculate_bmi(weight, height)
    for threshold in sorted(BMI_THRESHOLDS.keys(), reverse=True):
        if bmi >= threshold:
            return BMI_THRESHOLDS[threshold]
    return None


def generate_12_months() -> List[dict]:
    current_year = datetime.now(timezone.utc).year
    month_names = [calendar.month_abbr[i] for i in range(1, 13)]

    months = []
    for month in range(1, 13):
        month_data = {"db_format": f"{current_year}-{month:02d}", "chart_format": month_names[month - 1]}
        months.append(month_data)
    return months
