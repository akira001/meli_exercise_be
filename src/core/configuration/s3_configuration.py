import base64
import os
import re
import uuid as uuid4
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError
from fastapi import BackgroundTasks, UploadFile

from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import EXCEED_FILE_SIZE_LIMIT
from src.core.configs import settings
from src.core.exception.application_exceptions import ValidationException
from src.core.utils.function_utils import convert_image


class S3Configuration:

    def __init__(self, bucket_name, region_name):
        self.__s3_client = boto3.client("s3", region_name=region_name, endpoint_url="http://localhost:4566")
        self.__region_name = region_name
        self.__S3_BUCKET = bucket_name

    def upload_to_s3(self, file: UploadFile, background_tasks: BackgroundTasks, content: bytes) -> tuple[str, str]:
        # Generate unique filename
        uuid = str(uuid4.uuid4())
        key, key_compress = S3Configuration.build_key(uuid, file.filename)

        # Upload
        self.__s3_client.put_object(
            Bucket=self.__S3_BUCKET,
            Key=key,
            Body=content,
            ContentType=file.content_type,
        )

        background_tasks.add_task(self.__convert_image_async, key_compress, content, "webp")

        # Return public URL
        return uuid, f"https://{self.__S3_BUCKET}.s3.{self.__region_name}.amazonaws.com/{key}"

    def upload_base64_and_convert_image_to_s3(self, base64_src: str, background_tasks: BackgroundTasks) -> tuple[str, str]:

        match = re.match(r"data:(image/\w+);base64,(.*)", base64_src)
        if not match:
            raise ValueError("Invalid base64 image src")

        mime_type, b64_data = match.groups()
        ext = mime_type.split("/")[-1]  # png, jpg, etc.
        content = base64.b64decode(b64_data)

        # Validate max size 10MB
        if len(content) > settings.MAX_FILE_SIZE:
            raise ValidationException(message=EXCEED_FILE_SIZE_LIMIT.format(FILE_NAME=""), error_code=ErrorCode.VALIDATION_FAILED)

        # Generate unique filename
        uuid = str(uuid4.uuid4())
        key, key_compress = S3Configuration.build_key(uuid, ext)

        # Upload
        self.__s3_client.put_object(
            Bucket=self.__S3_BUCKET,
            Key=key,
            Body=content,
            ContentType=mime_type,
        )

        background_tasks.add_task(self.__convert_image_async, key_compress, content, "webp")

        # Return public URL
        return uuid, f"https://{self.__S3_BUCKET}.s3.{self.__region_name}.amazonaws.com/{key}"

    def delete_from_s3(self, keys: tuple[str, str]) -> bool:
        try:
            self.__s3_client.delete_object(Bucket=self.__S3_BUCKET, Delete={"Objects": [{"Key": key} for key in keys]})
            return True
        except ClientError as e:
            print(f"Error deleting {keys}: {e}")
            return False

    def delete_from_s3_by_file_url(self, file_url: str) -> bool:
        """
        Delete file from S3 based on its URL.
        """
        try:
            parsed = urlparse(file_url)
            key = parsed.path.lstrip("/")

            base, _ = os.path.splitext(key)
            webp_key = f"{base}.webp"
            object_keys = [key, webp_key]
            # remove leading /
            self.__s3_client.delete_objects(Bucket=self.__S3_BUCKET, Delete={"Objects": [{"Key": key} for key in object_keys]})
            return True
        except Exception as e:
            print(f"Error deleting {file_url}: {e}")
            return False

    def __convert_image_async(self, key_compress: str, img_bytes: bytes, format_type: str = "webp"):
        compressed_content: bytes = convert_image(img_bytes, format_type)

        self.__s3_client.put_object(
            Bucket=self.__S3_BUCKET,
            Key=key_compress,
            Body=compressed_content,
            ContentType=f"image/{format_type}",
        )

    @staticmethod
    def build_key(uuid: str, ext: str, extra_ext: str = "webp") -> tuple[str, str]:
        ext = ext.split(".")[-1] if ext.split(".") else ext
        return f"uploads/{uuid}.{ext}", f"uploads/{uuid}.{extra_ext}"


s3_config = S3Configuration(settings.S3_BUCKET, settings.REGION_BUCKET)
