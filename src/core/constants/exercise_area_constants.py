from dataclasses import dataclass
from typing import Dict, List, Optional, Set


@dataclass
class ExerciseArea:
    name_kr: str
    name_en: str
    level: int  # 0=Highest, 1=Major, 2=Middle, 3=Sub, 4=Classification
    parent: Optional[str] = None
    children: List[str] = None
    classification: Optional[str] = None

    def __post_init__(self):
        if self.children is None:
            self.children = []


# Level Constants
LEVEL_HIGHEST = 0  # 최상위 (Highest Region)
LEVEL_MAJOR = 1  # 대부위 (Major Region)
LEVEL_MIDDLE = 2  # 중부위 (Middle Region)
LEVEL_SUB = 3  # 소부위 (Sub Region)
LEVEL_CLASS = 4  # 부위 구분 (Region Classification)


class ExerciseAreaCode:
    # Highest Level
    BRAIN_HEALTH = "BRAIN_HEALTH"
    CARDIOVASCULAR = "CARDIOVASCULAR"
    FULL_BODY = "FULL_BODY"

    # Major Level
    BRAIN = "BRAIN"
    UPPER_BODY = "UPPER_BODY"
    LOWER_BODY = "LOWER_BODY"

    # Middle Level
    NECK = "NECK"
    SHOULDER = "SHOULDER"
    CHEST = "CHEST"
    BACK = "BACK"
    ABDOMEN = "ABDOMEN"
    ARM = "ARM"
    HAND = "HAND"
    WAIST = "WAIST"
    PELVIS = "PELVIS"
    LEG = "LEG"
    FOOT = "FOOT"

    # Sub Level
    UPPER_ARMS = "UPPER_ARMS"
    ELBOWS = "ELBOWS"
    FOREARMS = "FOREARMS"
    WRISTS = "WRISTS"
    FINGERS = "FINGERS"
    HIPS = "HIPS"
    HIP_JOINT = "HIP_JOINT"
    THIGHS = "THIGHS"
    KNEES = "KNEES"
    CALF = "CALF"
    ANKLES = "ANKLES"
    TOES = "TOES"

    # Classification Level
    JOINT = "JOINT"
    MUSCLE = "MUSCLE"


EXERCISE_AREAS: Dict[str, ExerciseArea] = {
    # Highest Region Level
    ExerciseAreaCode.BRAIN_HEALTH: ExerciseArea(
        name_kr="뇌건강",
        name_en="Brain Health",
        level=LEVEL_HIGHEST,
        parent=None,
        children=[ExerciseAreaCode.BRAIN_HEALTH],
        classification=None,
    ),
    ExerciseAreaCode.CARDIOVASCULAR: ExerciseArea(
        name_kr="심혈관",
        name_en="Cardiovascular",
        level=LEVEL_HIGHEST,
        parent=None,
        children=[ExerciseAreaCode.CARDIOVASCULAR],
        classification=None,
    ),
    ExerciseAreaCode.FULL_BODY: ExerciseArea(
        name_kr="전신",
        name_en="Whole Body",
        level=LEVEL_HIGHEST,
        parent=None,
        children=[ExerciseAreaCode.UPPER_BODY, ExerciseAreaCode.LOWER_BODY],
        classification=ExerciseAreaCode.JOINT,
    ),
    # Major Region Level
    ExerciseAreaCode.BRAIN: ExerciseArea(
        name_kr="두뇌",
        name_en="Brain",
        level=LEVEL_MAJOR,
        parent=ExerciseAreaCode.BRAIN_HEALTH,
        children=[ExerciseAreaCode.BRAIN],
        classification=None,
    ),
    ExerciseAreaCode.UPPER_BODY: ExerciseArea(
        name_kr="상체",
        name_en="Upper Body",
        level=LEVEL_MAJOR,
        parent=ExerciseAreaCode.FULL_BODY,
        children=[
            ExerciseAreaCode.NECK,
            ExerciseAreaCode.SHOULDER,
            ExerciseAreaCode.CHEST,
            ExerciseAreaCode.BACK,
            ExerciseAreaCode.ABDOMEN,
            ExerciseAreaCode.ARM,
            ExerciseAreaCode.HAND,
            ExerciseAreaCode.WAIST,
        ],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.LOWER_BODY: ExerciseArea(
        name_kr="하체",
        name_en="Lower Body",
        level=LEVEL_MAJOR,
        parent=ExerciseAreaCode.FULL_BODY,
        children=[ExerciseAreaCode.PELVIS, ExerciseAreaCode.LEG, ExerciseAreaCode.FOOT],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    # Middle Region Level
    ExerciseAreaCode.NECK: ExerciseArea(
        name_kr="목",
        name_en="Neck/Spine",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.NECK],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.SHOULDER: ExerciseArea(
        name_kr="어깨",
        name_en="Shoulder",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.SHOULDER],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.CHEST: ExerciseArea(
        name_kr="가슴",
        name_en="Chest",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.CHEST],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.BACK: ExerciseArea(
        name_kr="등",
        name_en="Back/Spine",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.BACK],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.ABDOMEN: ExerciseArea(
        name_kr="배",
        name_en="Abdomen",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.ABDOMEN],
        classification=None,
    ),
    ExerciseAreaCode.ARM: ExerciseArea(
        name_kr="팔",
        name_en="Arm",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.UPPER_ARMS, ExerciseAreaCode.ELBOWS, ExerciseAreaCode.FOREARMS],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.HAND: ExerciseArea(
        name_kr="손",
        name_en="Hand",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.WRISTS, ExerciseAreaCode.FINGERS],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.WAIST: ExerciseArea(
        name_kr="허리",
        name_en="Waist",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.UPPER_BODY,
        children=[ExerciseAreaCode.WAIST],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.PELVIS: ExerciseArea(
        name_kr="골반",
        name_en="Pelvis",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.LOWER_BODY,
        children=[ExerciseAreaCode.HIPS, ExerciseAreaCode.HIP_JOINT],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.LEG: ExerciseArea(
        name_kr="다리",
        name_en="Leg",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.LOWER_BODY,
        children=[ExerciseAreaCode.THIGHS, ExerciseAreaCode.KNEES, ExerciseAreaCode.CALF],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.FOOT: ExerciseArea(
        name_kr="발",
        name_en="Foot",
        level=LEVEL_MIDDLE,
        parent=ExerciseAreaCode.LOWER_BODY,
        children=[ExerciseAreaCode.ANKLES, ExerciseAreaCode.TOES],
        classification=ExerciseAreaCode.JOINT,
    ),
    # Sub Region Level
    ExerciseAreaCode.UPPER_ARMS: ExerciseArea(
        name_kr="상완",
        name_en="Upper Arm",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.ARM,
        children=[ExerciseAreaCode.UPPER_ARMS],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.ELBOWS: ExerciseArea(
        name_kr="팔꿈치",
        name_en="Elbows",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.ARM,
        children=[ExerciseAreaCode.ELBOWS],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.FOREARMS: ExerciseArea(
        name_kr="전완",
        name_en="Forearms",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.ARM,
        children=[ExerciseAreaCode.FOREARMS],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.WRISTS: ExerciseArea(
        name_kr="손목",
        name_en="Wrists",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.HAND,
        children=[ExerciseAreaCode.WRISTS],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.FINGERS: ExerciseArea(
        name_kr="손가락",
        name_en="Fingers",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.HAND,
        children=[ExerciseAreaCode.FINGERS],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.HIPS: ExerciseArea(
        name_kr="엉덩이",
        name_en="Hips",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.PELVIS,
        children=[ExerciseAreaCode.HIPS],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.HIP_JOINT: ExerciseArea(
        name_kr="고관절",
        name_en="Hip Joint",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.PELVIS,
        children=[ExerciseAreaCode.HIP_JOINT],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.THIGHS: ExerciseArea(
        name_kr="허벅지",
        name_en="Thighs",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.LEG,
        children=[ExerciseAreaCode.THIGHS],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.KNEES: ExerciseArea(
        name_kr="무릎",
        name_en="Knees",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.LEG,
        children=[ExerciseAreaCode.KNEES],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.CALF: ExerciseArea(
        name_kr="종아리",
        name_en="Calf",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.LEG,
        children=[ExerciseAreaCode.CALF],
        classification=ExerciseAreaCode.MUSCLE,
    ),
    ExerciseAreaCode.ANKLES: ExerciseArea(
        name_kr="발목",
        name_en="Ankles",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.FOOT,
        children=[ExerciseAreaCode.ANKLES],
        classification=ExerciseAreaCode.JOINT,
    ),
    ExerciseAreaCode.TOES: ExerciseArea(
        name_kr="발가락",
        name_en="Toes",
        level=LEVEL_SUB,
        parent=ExerciseAreaCode.FOOT,
        children=[ExerciseAreaCode.TOES],
        classification=ExerciseAreaCode.JOINT,
    ),
}


_NAME_KR_TO_CODE: Dict[str, str] = {area.name_kr: code for code, area in EXERCISE_AREAS.items()}


def get_code_from_name(korean_name: str) -> Optional[str]:
    return _NAME_KR_TO_CODE.get(korean_name)


def get_children(area_code: str) -> List[str]:
    area = EXERCISE_AREAS.get(area_code)
    return area.children if area else []


def get_all_child(area_code: str) -> List[str]:
    if not area_code:
        return []

    leaves: List[str] = []
    visited: Set[str] = set()

    children = list(get_children(area_code) or [])
    while children:
        code = children.pop()
        if code in visited:
            continue
        visited.add(code)

        children_code = get_children(code) or []
        real_children = [c for c in children_code if c != code]

        if not real_children:
            leaves.append(code)
        else:
            children.extend(real_children)

    return leaves
