import os
import re
from io import BytesIO
from urllib.parse import urlparse, urlunparse

from bs4 import BeautifulSoup
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import (
    DUPLICATE_PHONE_NUMBER,
    EXCEED_FILE_SIZE_LIMIT,
    UNSUPPORTED_EXTENSION_IMG,
)
from src.core.configs import settings
from src.core.configuration.redis_configuration import redis_service
from src.core.constants.step_core_constants import WALKING_MESSAGES, WALKING_TYPES
from src.core.exception.application_exceptions import ValidationException
from src.core.models.models import UserModel

USER_SESSION_PREFIX = "user_session"


def validate_phone_number_exists(phone_number: str, db: Session) -> bool:
    exist = db.execute(
        select(func.count(UserModel.id)).where(UserModel.phone == phone_number, UserModel.deleted_at.is_(None))
    ).scalar()
    if exist > 0:
        raise ValidationException(message=DUPLICATE_PHONE_NUMBER, error_code=ErrorCode.DUPLICATE_PHONE_NUMBER)
    return False


def validate_file(file, content: bytes):

    file_size = len(content)
    if file_size > settings.MAX_FILE_SIZE:
        raise ValidationException(
            message=EXCEED_FILE_SIZE_LIMIT.format(FILE_NAME=file.filename), error_code=ErrorCode.VALIDATION_FAILED
        )

    ext = file.filename.lower().rsplit(".", 1)[-1]
    ext = f".{ext}"
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise ValidationException(
            message=UNSUPPORTED_EXTENSION_IMG.format(FILE_NAME=file.filename, ALLOWED_EXTENSIONS=settings.ALLOWED_EXTENSIONS),
            error_code=ErrorCode.VALIDATION_FAILED,
        )

    return file_size / 1024


def is_base64_image(src: str) -> bool:
    """
    Check if the src is a base64 encoded image.
    """
    if not src:
        return False
    return bool(re.match(r"^data:image/\w+;base64,", src))


def is_public_url(src: str) -> bool:
    """
    Check if the src is a public HTTP/HTTPS URL.
    """
    if not src:
        return False
    return src.startswith("http://") or src.startswith("https://")


def convert_image(image_bytes: bytes, format_type: str = "webp") -> bytes:
    """
    Convert image (JPEG, PNG, etc.) → AVIF format.
    - quality: 0–100 (lower = smaller size)
    Returns AVIF image bytes.
    """
    img = Image.open(BytesIO(image_bytes))

    # Ensure correct color mode (AVIF supports RGB and RGBA)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")

    original_kb = len(image_bytes) / 1024
    quality = get_compression_quality(original_kb)

    buffer = BytesIO()
    img.save(buffer, format=format_type.upper(), quality=quality, method=6)
    return buffer.getvalue()


def replace_img_src_with(html_content: str, extension: str) -> str:
    """
    Replace all image src URLs in HTML with their AVIF versions.
    Example: https://.../photo.png → https://.../photo.avif
    """
    soup = BeautifulSoup(html_content, "html.parser")

    for img in soup.find_all("img", src=True):
        src = img["src"]

        # Skip data URLs (like base64)
        if src.startswith("data:"):
            continue

        # Only process URLs from our S3 bucket
        if settings.S3_BUCKET not in src:
            continue

        new_extension = f".{extension}"
        # Only replace if not already .avif
        if not src.lower().endswith(new_extension):
            new_src = re.sub(r"\.(png|jpg|jpeg|gif)$", new_extension, src, flags=re.IGNORECASE)
            img["src"] = new_src

    return str(soup)


def replace_url_extension(url: str, new_ext: str) -> str:
    parts = urlparse(url)
    base, _ = os.path.splitext(parts.path)
    new_path = base + (new_ext if new_ext.startswith(".") else f".{new_ext}")
    return str(urlunparse(parts._replace(path=new_path)))


def remove_img_tags(html: str, allowed_tags=("p", "br")) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(True):  # True matches all tags
        if tag.name not in allowed_tags:
            tag.unwrap()  # remove tag but keep content
    return str(soup)


def remove_all_tags(html: str) -> str:
    """Remove all HTML tags and return plain text."""
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator=" ", strip=True)


def get_compression_quality(file_size_kb: float, target_kb: int = 400, alpha: float = 1) -> int:
    """
    Estimate a single AVIF/WEBP quality value (1..95) based on file size (KB),
    aiming to produce an output roughly <= target_kb. No loops, just math.
    - file_size_kb: input file size in KB
    - target_kb: desired max output size in KB (default 500)
    - alpha: exponent controlling aggressiveness (0.0..1.0). 0.5 = sqrt scaling.
    """
    if file_size_kb <= 0:
        raise ValueError("file_size_kb must be > 0")

    # raw formula
    raw_q = 95.0 * (target_kb / file_size_kb) ** alpha

    # clamp to Pillow-acceptable range (1..95)
    quality = max(1, min(95, raw_q))
    return int(round(quality))


def trim_text(text: str, max_length: int = 150) -> str:
    return (text or "")[:max_length]


def validate_user_session(user_id: str, session_id: str) -> bool:
    session_key = f"{USER_SESSION_PREFIX}:{user_id}:{session_id}"
    return redis_service.exists(session_key)


def calculate_step_per_minute(steps: int, duration_minutes: float) -> float:
    if duration_minutes <= 0:
        return 0.0
    return round(steps / duration_minutes, 1)


def get_walking_type(steps_per_minute: float) -> str:
    for w_type, params in WALKING_TYPES.items():
        if params["steps_per_minute"][0] <= steps_per_minute < params["steps_per_minute"][1]:
            return w_type
    return ""


def get_step_message_by_type(walking_type: str) -> str:
    walking_message = ""
    for w_type, params in WALKING_MESSAGES.items():
        if w_type == walking_type:
            walking_message = params["message"]

    return walking_message


def calculate_distance(steps: int, step_length_cm: int) -> float:
    distance_km = (steps * step_length_cm) / 100000.0
    return distance_km


def calculate_average_speed(distance_km: float, duration_minutes: float) -> float:
    if duration_minutes <= 0:
        return 0.0
    hours = duration_minutes / 60.0
    average_speed = distance_km / hours
    return average_speed


def round_float(value: float, decimals: int = 1) -> float:
    return round(value, decimals)
