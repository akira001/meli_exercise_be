WALKING_TYPES = {
    "daily": {
        "name": "Daily walking (walking)",
        "steps_per_minute": [0, 100],
        "categories": [
            {"range": [0, 1999], "points": {}},
            {"range": [2000, 3999], "points": {"ENDURANCE": 1, "LOWER_BODY": 0.1, "STRENGTH": 1}},
            {
                "range": [4000, 5999],
                "points": {"ENDURANCE": 1, "LOWER_BODY": 0.1, "STRENGTH": 1, "BRAIN_HEALTH": 0.1, "CARDIOVASCULAR": 0.1},
            },
            {
                "range": [6000, 7999],
                "points": {
                    "ENDURANCE": 1,
                    "LOWER_BODY": 0.2,
                    "STRENGTH": 1,
                    "BRAIN_HEALTH": 0.2,
                    "CARDIOVASCULAR": 0.2,
                    "BALANCE": 1,
                },
            },
            {
                "range": [8000, 9999],
                "points": {
                    "ENDURANCE": 1,
                    "LOWER_BODY": 0.3,
                    "STRENGTH": 1,
                    "BRAIN_HEALTH": 0.3,
                    "CARDIOVASCULAR": 0.3,
                    "BALANCE": 1,
                },
            },
            {
                "range": [10000, float("inf")],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.4,
                    "STRENGTH": 1,
                    "BRAIN_HEALTH": 0.4,
                    "CARDIOVASCULAR": 0.4,
                    "BALANCE": 1,
                },
            },
        ],
    },
    "promotion": {
        "name": "Health Promotion Walking (Moderate Aerobic)",
        "steps_per_minute": [100, 120],
        "categories": [
            {"range": [0, 1999], "points": {"ENDURANCE": 1, "LOWER_BODY": 0.1, "STRENGTH": 1}},
            {
                "range": [2000, 3999],
                "points": {
                    "ENDURANCE": 1,
                    "LOWER_BODY": 0.1,
                    "STRENGTH": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.1,
                    "CARDIOVASCULAR": 0.1,
                },
            },
            {
                "range": [4000, 5999],
                "points": {
                    "ENDURANCE": 1,
                    "LOWER_BODY": 0.2,
                    "STRENGTH": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.2,
                    "CARDIOVASCULAR": 0.2,
                },
            },
            {
                "range": [6000, 7999],
                "points": {
                    "ENDURANCE": 1,
                    "LOWER_BODY": 0.3,
                    "STRENGTH": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.3,
                    "CARDIOVASCULAR": 0.3,
                },
            },
            {
                "range": [8000, 9999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.4,
                    "STRENGTH": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.4,
                    "CARDIOVASCULAR": 0.4,
                },
            },
            {
                "range": [10000, float("inf")],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.5,
                    "STRENGTH": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.5,
                    "CARDIOVASCULAR": 0.5,
                },
            },
        ],
    },
    "power": {
        "name": "Power Walking (Weight Loss, Cardiopulmonary Rehabilitation)",
        "steps_per_minute": [120, 140],
        "categories": [
            {
                "range": [0, 1999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.1,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.1,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.1,
                    "CARDIOVASCULAR": 0.1,
                },
            },
            {
                "range": [2000, 3999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.2,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.2,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.2,
                    "CARDIOVASCULAR": 0.2,
                },
            },
            {
                "range": [4000, 5999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.3,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.3,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.3,
                    "CARDIOVASCULAR": 0.3,
                },
            },
            {
                "range": [6000, 7999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.4,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.4,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.4,
                    "CARDIOVASCULAR": 0.4,
                },
            },
            {
                "range": [8000, 9999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.5,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.5,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.5,
                    "CARDIOVASCULAR": 0.5,
                },
            },
            {
                "range": [10000, float("inf")],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.6,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.6,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.6,
                    "CARDIOVASCULAR": 0.6,
                },
            },
        ],
    },
    "brisk": {
        "name": "Walking at a brisk pace (Bordering on Running)",
        "steps_per_minute": [140, float("inf")],
        "categories": [
            {
                "range": [0, 1999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.2,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.2,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.2,
                    "CARDIOVASCULAR": 0.2,
                },
            },
            {
                "range": [2000, 3999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.3,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.3,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.3,
                    "CARDIOVASCULAR": 0.3,
                },
            },
            {
                "range": [4000, 5999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.4,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.4,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.4,
                    "CARDIOVASCULAR": 0.4,
                },
            },
            {
                "range": [6000, 7999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.5,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.5,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.5,
                    "CARDIOVASCULAR": 0.5,
                },
            },
            {
                "range": [8000, 9999],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.6,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.6,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.6,
                    "CARDIOVASCULAR": 0.6,
                },
            },
            {
                "range": [10000, float("inf")],
                "points": {
                    "ENDURANCE": 1,
                    "FULL_BODY": 0.7,
                    "STRENGTH": 1,
                    "LOWER_BODY": 0.7,
                    "MOBILITY": 1,
                    "BALANCE": 1,
                    "BRAIN_HEALTH": 0.7,
                    "CARDIOVASCULAR": 0.7,
                },
            },
        ],
    },
}

WALKING_MESSAGES = {
    "daily": {"steps_per_minute": {"F": [0, 99], "M": [0, 99]}, "message": "오늘은 산책수준의 일상걷기를 했어요"},
    "promotion": {"steps_per_minute": {"F": [100, 119], "M": [120, 139]}, "message": "오늘은 씩씩하게 걸어다니셨네요!"},
    "power": {"steps_per_minute": {"F": [120, 139], "M": [140, 159]}, "message": "건강해지기로 작정을 하셨군요!"},
    "brisk": {
        "steps_per_minute": {"F": [140, float("inf")], "M": [160, float("inf")]},
        "message": "와우, 오늘은 거의 날아다니셨네요.",
    },
}

WALKING_TITLE = "와우! 오늘 걸음 수 10000보 를 달성했어요!"
