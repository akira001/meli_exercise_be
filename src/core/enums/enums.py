from enum import Enum
from pathlib import Path
from urllib.parse import urlparse

from src.core.commons.error_message_commons import UNSUPPORTED_MEDIA_TYPE
from src.core.exception.application_exceptions import UnsupportedMediaTypeException


class Role(Enum):
    SUPER_ADMIN = ("SA", "Super Admin")
    GENERAL_CONTENT_MANAGER = ("GCM", "General Content Manager")
    GENERAL_SERVICE_MANAGER = ("GSM", "General Service Manager")
    API_AGENT = ("AA", "API Agent")
    SERVICE_SUPER_ADMIN = ("SSA", "Service Super Admin")
    SERVICE_SUB_ADMIN = ("SUB", "Service Sub Admin")
    USER_PLAYER = ("USER", "User / Player")
    USER_SUBSCRIBER = ("SRB", "User/ Subscriber")
    CHANEL_ADMIN = ("CHA", "Channel Admin")


class Action(Enum):
    CREATE = "CREATE"
    READ = "READ"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class Gender(Enum):
    MALE = "M"
    FEMALE = "F"


class Feature(Enum):
    BASIC_INFORMATION = "BASIC_INFORMATION"
    WORKOUT = "WORKOUT"
    STEP = "STEP"
    SUMMARY = "SUMMARY"
    ACCOUNT_SETTING = "ACCOUNT_SETTING"
    QUESTIONNAIRE = "QUESTIONNAIRE"
    MEMBER_SETTING = "MEMBER_SETTING"
    ONGOING_PROGRAM = "ONGOING_PROGRAM"
    INQUIRY = "INQUIRY"


class FeatureDetail(Enum):
    ACCOUNT_SETTING_AGENT_ADMIN = "Account Setting: API Agent Admin"
    ACCOUNT_SETTING_AGENT_CONTENT_MANAGER = "Account Setting: General Content Manager"
    ACCOUNT_SETTING_SERVICE_MANAGER = "Account Setting: General Service Manager"
    ACCOUNT_SETTING_SUPER_ADMIN = "Account Setting: Super Admin"
    ACCOUNT_SETTING_SERVICE_SUPER_ADMIN = "Account Setting: Service Super Admin"
    ACCOUNT_SETTING_SERVICE_SUB_ADMIN = "Account Setting: Service Sub Admin"
    ACCOUNT_SETTING_SERVICE_USER = "Account Setting: Service User/Player"
    QUESTIONNAIRE = "Details Questionnaire"
    CHAT_CHANNEL = "User Customer Consultant & Support Chat Channel"
    MEMBER_SETTING_SERVICE_SUPER_ADMIN = "Member Setting: Service Super Admin"
    MEMBER_SETTING_SERVICE_SUB_ADMIN = "Member Setting: Service Sub Admin"


class WebType(Enum):
    AGENCY = "AGENCY"
    API_AGENT = "API_AGENT"
    SERVICE = "SERVICE"


class CountryCode(Enum):
    KOREAN = "82"


class MediaType(Enum):
    THUMBNAIL = "thumbnail"
    MEDIA = "media"


class DifficultyLevel(Enum):
    EASY = "EASY"
    NORMAL = "NORMAL"
    HARD = "HARD"


class BMIStatus(str, Enum):
    NOT_ENTERED = "미입력"
    UNDERWEIGHT = "저체중"
    NORMAL = "정상"
    OVERWEIGHT = "과체중"
    OBESITY = "비만"
    SEVERE_OBESITY = "고도비만"


class HealthHistoryType(str, Enum):
    BMI = "BMI"
    BLOOD_SUGAR = "BLOOD_SUGAR"
    BLOOD_PRESSURE = "BLOOD_PRESSURE"


class BloodSugarStatus(str, Enum):
    NOT_ENTERED = "미입력"
    HYPOGLYCEMIA = "저혈당"
    NORMAL = "정상"
    CAUTION = "주의"
    DIABETES_RISK = "당뇨위험"
    DIABETES = "당뇨병"


class BloodSugarType(str, Enum):
    AFTER_MEAL = "AFTER_MEAL"
    FASTING = "FASTING"


class BloodPressureStatus(str, Enum):
    NOT_ENTERED = "미입력"
    HYPOTENSION = "저혈압"
    NORMAL = "정상"
    CAUTION = "주의"
    STAGE_ONE_HYPERTENSION = "1기고혈압"
    STAGE_TWO_HYPERTENSION = "2기고혈압"


class BloodPressureType(str, Enum):
    SYSTOLIC = "SYSTOLIC"
    DIASTOLIC = "DIASTOLIC"


class BodyPartType(str, Enum):
    BRAIN_HEALTH = "두뇌활동"
    CARDIOVASCULAR = "심혈관"
    CHEST = "가슴"
    NECK = "목"
    UPPER_ARMS = "상완"
    SHOULDER = "어깨"
    FOREARMS = "전완"
    BACK = "등"
    ABDOMEN = "배"
    ELBOWS = "팔꿈치"
    WAIST = "허리"
    WRISTS = "손목"
    HIPS = "엉덩이"
    FINGERS = "손가락"
    THIGHS = "허벅지"
    HIP_JOINT = "고관절"
    CALF = "종아리"
    KNEES = "무릎"
    TOES = "발가락"
    ANKLES = "발목"


class HighestRegionBody(str, Enum):
    BRAIN_HEALTH = "두뇌활동"
    CARDIOVASCULAR = "심혈관"
    FULL_BODY = "전신"


class MajorRegionBody(str, Enum):
    UPPER_BODY = "상체"
    LOWER_BODY = "하체"


class MiddleSubRegionBody(str, Enum):
    ARM = "팔"
    HAND = "손"
    PELVIS = "골반"
    LEG = "다리"
    FOOT = "발"


class WorkoutAttribute(str, Enum):
    BALANCE = "밸런스"
    ENDURANCE = "지구력"
    STRENGTH = "근력"
    MOBILITY = "가동성"
    FLEXIBILITY = "유연성"


class RegionClassification(str, Enum):
    JOINT = "관절"
    MUSCLE = "근육"


class OperatingSystem(str, Enum):
    ANDROID = "Android"
    IOS = "iOS"
    OTHERS = "others"


class MemberStatus(str, Enum):
    REHAB = "Rehab"
    GENERAL = "General"
    DORMANT = "Dormant"
    WITHDRAWN = "Withdrawn"


class ProtocolStatus(str, Enum):
    APPLY = "APPLY"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    POSTPONED = "POSTPONED"


class JoinMethod(str, Enum):
    JOIN = "Join"
    INVITATION = "Invitation"
    REGISTRATION = "Registration"


class SearchType(str, Enum):
    PHONE = "PHONE"
    SURGERY = "SURGERY"
    CHANEL = "CHANEL"


class ExerciseDivisionType(str, Enum):
    INDIVIDUAL = "Individual"
    RECOMMENDATION = "Recommendation"
    FILL = "Fill"


class ExerciseType(str, Enum):
    WORKOUT = "Workout"
    ROUTINE = "Routine"


class InquiryState(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"


class InquiryStatus(str, Enum):
    READ = "READ"
    UNREAD = "UNREAD"


class TenantType(str, Enum):
    MELI = "MELi"
    DAECHAN = "대찬병원"


class InquirySearchType(str, Enum):
    MEMBER_NAME = "MEMBER_NAME"
    PHONE = "PHONE"
    QUESTION = "QUESTION"


EXTENSION_MAP = {
    # Thumbnail
    ".jpg": MediaType.THUMBNAIL,
    ".jpeg": MediaType.THUMBNAIL,
    ".png": MediaType.THUMBNAIL,
    ".gif": MediaType.THUMBNAIL,
    ".webp": MediaType.THUMBNAIL,
    # MEDIA
    ".mp4": MediaType.MEDIA,
    ".m3u8": MediaType.MEDIA,
    ".ts": MediaType.MEDIA,
}


def get_media_type(url: str) -> MediaType:
    ext = Path(urlparse(url).path).suffix.lower()
    media_type = EXTENSION_MAP.get(ext)
    if media_type is None:
        raise UnsupportedMediaTypeException(UNSUPPORTED_MEDIA_TYPE.format(extension=ext))

    return media_type
