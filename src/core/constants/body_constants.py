SCORE_REDUCE_RATE = 0.1
WORKOUT_BODY_POINTS = 0.7
MAX_DAILY_POINTS = 1.4
MAX_BODY_SCORE = 200.0


REGION_TO_BODY_PART_FOR_STEP = {
    "UPPER_BODY": [
        "NECK",
        "SHOULDER",
        "CHEST",
        "BACK",
        "ABDOMEN",
        "UPPER_ARMS",
        "ELBOWS",
        "FOREARMS",
        "WRISTS",
        "FINGERS",
        "WAIST",
    ],
    "LOWER_BODY": ["THIGHS", "KNEES", "CALF", "ANKLES", "TOES", "HIP_JOINT", "HIPS"],
    "FULL_BODY": [
        "CHEST",
        "NECK",
        "UPPER_ARMS",
        "SHOULDER",
        "FOREARMS",
        "BACK",
        "ABDOMEN",
        "ELBOWS",
        "WAIST",
        "WRISTS",
        "HIPS",
        "FINGERS",
        "THIGHS",
        "HIP_JOINT",
        "CALF",
        "KNEES",
        "TOES",
        "ANKLES",
    ],
    "BRAIN_HEALTH": ["BRAIN_HEALTH"],
    "CARDIOVASCULAR": ["CARDIOVASCULAR"],
}


HIGHEST_REGION_BODY = ["BRAIN_HEALTH", "CARDIOVASCULAR", "FULL_BODY"]


MAJOR_REGION_BODY = {
    "UPPER_BODY": ["NECK", "SHOULDER", "CHEST", "BACK", "ABDOMEN", "ARM", "HAND", "WAIST"],
    "LOWER_BODY": ["PELVIS", "LEG", "FOOT"],
}


MIDDLE_SUB_REGION = {
    "ARM": ["UPPER_ARMS", "FOREARMS", "ELBOWS"],
    "HAND": ["WRISTS", "FINGERS"],
    "PELVIS": ["HIPS", "HIP_JOINT"],
    "LEG": ["THIGHS", "KNEES", "CALF"],
    "FOOT": ["ANKLES", "TOES"],
}


REGION_CLASSIFICATION_BODY = {
    "JOINT": ["NECK", "SHOULDER", "BACK", "ELBOWS", "WRISTS", "FINGERS", "HIP_JOINT", "KNEES", "ANKLES", "TOES"],
    "MUSCLE": ["CHEST", "UPPER_ARMS", "FOREARMS", "WAIST", "HIPS", "CALF"],
}
