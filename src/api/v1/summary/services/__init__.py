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


def get_bmi_status(weight: float, height: float):
    if weight is None or height is None or weight == 0 or height == 0:
        return BMIStatus.NOT_ENTERED
    bmi = (weight / (height * height)) * 10000
    for threshold in sorted(BMI_THRESHOLDS.keys(), reverse=True):
        if bmi >= threshold:
            return BMI_THRESHOLDS[threshold]
    return None
