from enum import Enum
from pathlib import Path
from urllib.parse import urlparse

from src.core.commons.error_message_commons import UNSUPPORTED_MEDIA_TYPE
from src.core.exception.application_exceptions import UnsupportedMediaTypeException


class Role(Enum):
    USER = "USER"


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
