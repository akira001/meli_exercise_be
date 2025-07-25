SCORE_REDUCE_RATE = 0.1
WORKOUT_BODY_POINTS = 0.7
MAX_DAILY_POINTS = 1.4
MAX_BODY_SCORE = 200.0


WALKING_TYPES = {
    "daily": {
        "name": "Daily walking (walking)",
        "steps_per_minute": [0, 100],
        "categories": [
            {"range": [0, 1999], "points": {}},
            {"range": [2000, 3999], "points": {"LOWER_BODY": 0.1}},
            {"range": [4000, 5999], "points": {"LOWER_BODY": 0.1, "BRAIN_HEALTH": 0.1, "CARDIOVASCULAR": 0.1}},
            {"range": [6000, 7999], "points": {"LOWER_BODY": 0.2, "BRAIN_HEALTH": 0.2, "CARDIOVASCULAR": 0.2}},
            {"range": [8000, 9999], "points": {"LOWER_BODY": 0.3, "BRAIN_HEALTH": 0.3, "CARDIOVASCULAR": 0.3}},
            {
                "range": [10000, float("inf")],
                "points": {"LOWER_BODY": 0.4, "FULL_BODY": 0.4, "BRAIN_HEALTH": 0.4, "CARDIOVASCULAR": 0.4},
            },
        ],
    },
    "promotion": {
        "name": "Health Promotion Walking (Moderate Aerobic)",
        "steps_per_minute": [100, 120],
        "categories": [
            {"range": [0, 1999], "points": {"LOWER_BODY": 0.1}},
            {"range": [2000, 3999], "points": {"LOWER_BODY": 0.1, "BRAIN_HEALTH": 0.1, "CARDIOVASCULAR": 0.1}},
            {"range": [4000, 5999], "points": {"LOWER_BODY": 0.2, "BRAIN_HEALTH": 0.2, "CARDIOVASCULAR": 0.2}},
            {"range": [6000, 7999], "points": {"LOWER_BODY": 0.3, "BRAIN_HEALTH": 0.3, "CARDIOVASCULAR": 0.3}},
            {"range": [8000, 9999], "points": {"LOWER_BODY": 0.4, "FULL_BODY": 0.4, "BRAIN_HEALTH": 0.4, "CARDIOVASCULAR": 0.4}},
            {
                "range": [10000, float("inf")],
                "points": {"LOWER_BODY": 0.5, "FULL_BODY": 0.5, "BRAIN_HEALTH": 0.5, "CARDIOVASCULAR": 0.5},
            },
        ],
    },
    "power": {
        "name": "Power Walking (Weight Loss, Cardiopulmonary Rehabilitation)",
        "steps_per_minute": [120, 140],
        "categories": [
            {"range": [0, 1999], "points": {"FULL_BODY": 0.1, "LOWER_BODY": 0.1, "BRAIN_HEALTH": 0.1, "CARDIOVASCULAR": 0.1}},
            {"range": [2000, 3999], "points": {"FULL_BODY": 0.2, "LOWER_BODY": 0.2, "BRAIN_HEALTH": 0.2, "CARDIOVASCULAR": 0.2}},
            {"range": [4000, 5999], "points": {"FULL_BODY": 0.3, "LOWER_BODY": 0.3, "BRAIN_HEALTH": 0.3, "CARDIOVASCULAR": 0.3}},
            {"range": [6000, 7999], "points": {"FULL_BODY": 0.4, "LOWER_BODY": 0.4, "BRAIN_HEALTH": 0.4, "CARDIOVASCULAR": 0.4}},
            {"range": [8000, 9999], "points": {"FULL_BODY": 0.5, "LOWER_BODY": 0.5, "BRAIN_HEALTH": 0.5, "CARDIOVASCULAR": 0.5}},
            {
                "range": [10000, float("inf")],
                "points": {"FULL_BODY": 0.6, "LOWER_BODY": 0.6, "BRAIN_HEALTH": 0.6, "CARDIOVASCULAR": 0.6},
            },
        ],
    },
    "brisk": {
        "name": "Walking at a brisk pace (Bordering on Running)",
        "steps_per_minute": [140, float("inf")],
        "categories": [
            {"range": [0, 1999], "points": {"FULL_BODY": 0.2, "LOWER_BODY": 0.2, "BRAIN_HEALTH": 0.2, "CARDIOVASCULAR": 0.2}},
            {"range": [2000, 3999], "points": {"FULL_BODY": 0.3, "LOWER_BODY": 0.3, "BRAIN_HEALTH": 0.3, "CARDIOVASCULAR": 0.3}},
            {"range": [4000, 5999], "points": {"FULL_BODY": 0.4, "LOWER_BODY": 0.4, "BRAIN_HEALTH": 0.4, "CARDIOVASCULAR": 0.4}},
            {"range": [6000, 7999], "points": {"FULL_BODY": 0.5, "LOWER_BODY": 0.5, "BRAIN_HEALTH": 0.5, "CARDIOVASCULAR": 0.5}},
            {"range": [8000, 9999], "points": {"FULL_BODY": 0.6, "LOWER_BODY": 0.6, "BRAIN_HEALTH": 0.6, "CARDIOVASCULAR": 0.6}},
            {
                "range": [10000, float("inf")],
                "points": {"FULL_BODY": 0.7, "LOWER_BODY": 0.7, "BRAIN_HEALTH": 0.7, "CARDIOVASCULAR": 0.7},
            },
        ],
    },
}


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
