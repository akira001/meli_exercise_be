import calendar
import json
from datetime import datetime, timezone
from typing import List, Optional

from src.core.enums.enums import (
    BloodPressureStatus,
    BloodSugarStatus,
    BloodSugarType,
    BMIStatus,
)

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


AFTER_MEAL_BLOOD_SUGAR_THRESHOLDS = {
    200: BloodSugarStatus.DIABETES,
    160: BloodSugarStatus.DIABETES_RISK,
    140: BloodSugarStatus.CAUTION,
    71: BloodSugarStatus.NORMAL,
    float("-inf"): BloodSugarStatus.HYPOGLYCEMIA,
}


FASTING_BLOOD_SUGAR_THRESHOLDS = {
    126: BloodSugarStatus.DIABETES,
    110: BloodSugarStatus.DIABETES_RISK,
    100: BloodSugarStatus.CAUTION,
    71: BloodSugarStatus.NORMAL,
    float("-inf"): BloodSugarStatus.HYPOGLYCEMIA,
}


SYSTOLIC_THRESHOLDS = {
    160: BloodPressureStatus.STAGE_TWO_HYPERTENSION,
    140: BloodPressureStatus.STAGE_ONE_HYPERTENSION,
    120: BloodPressureStatus.CAUTION,
    100: BloodPressureStatus.NORMAL,
    float("-inf"): BloodPressureStatus.HYPOTENSION,
}

DIASTOLIC_THRESHOLDS = {
    100: BloodPressureStatus.STAGE_TWO_HYPERTENSION,
    90: BloodPressureStatus.STAGE_ONE_HYPERTENSION,
    80: BloodPressureStatus.CAUTION,
    60: BloodPressureStatus.NORMAL,
    float("-inf"): BloodPressureStatus.HYPOTENSION,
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


def get_blood_sugar_status(metric: Optional[float], blood_sugar_type: BloodSugarType):
    if metric is None or metric == 0:
        return BloodSugarStatus.NOT_ENTERED

    thresholds = (
        AFTER_MEAL_BLOOD_SUGAR_THRESHOLDS
        if blood_sugar_type == BloodSugarType.AFTER_MEAL
        else FASTING_BLOOD_SUGAR_THRESHOLDS if blood_sugar_type == BloodSugarType.FASTING else None
    )

    if thresholds:
        for threshold in sorted(thresholds.keys(), reverse=True):
            if metric >= threshold:
                return thresholds[threshold]

    return None


def get_blood_pressure_status(systolic: Optional[float], diastolic: Optional[float]):
    if systolic is None or diastolic is None or systolic == 0 or diastolic == 0:
        return BloodPressureStatus.NOT_ENTERED

    systolic_status = None
    for threshold in sorted(SYSTOLIC_THRESHOLDS.keys(), reverse=True):
        if systolic >= threshold:
            systolic_status = SYSTOLIC_THRESHOLDS[threshold]
            break

    diastolic_status = None
    for threshold in sorted(DIASTOLIC_THRESHOLDS.keys(), reverse=True):
        if diastolic >= threshold:
            diastolic_status = DIASTOLIC_THRESHOLDS[threshold]
            break

    status_severity = [
        BloodPressureStatus.NORMAL,
        BloodPressureStatus.HYPOTENSION,
        BloodPressureStatus.CAUTION,
        BloodPressureStatus.STAGE_ONE_HYPERTENSION,
        BloodPressureStatus.STAGE_TWO_HYPERTENSION,
    ]
    systolic_severity = status_severity.index(systolic_status)
    diastolic_severity = status_severity.index(diastolic_status)

    return status_severity[max(systolic_severity, diastolic_severity)]


def parse_attributes_from_record(record_attributes: str) -> dict:
    if not record_attributes:
        return {}

    try:
        parsed = json.loads(record_attributes)
        return parsed[0] if parsed else {}
    except (json.JSONDecodeError, TypeError, IndexError):
        return {}
