import os

from pydantic import computed_field
from pydantic_core import MultiHostUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ACCESS_TOKEN_EXPIRE_MINUTES: int = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 15)
    REFRESH_TOKEN_EXPIRE_DAY: int = os.getenv("REFRESH_TOKEN_EXPIRE_DAY", 1)
    ALGORITHM: str = "HS256"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024
    ALLOWED_EXTENSIONS: tuple[str, str, str, str] = (".jpg", ".jpeg", ".png", ".gif")
    MAX_ATTACHMENTS: int = 10
    S3_BUCKET: str = os.getenv("S3_BUCKET_NAME", "meli-notification-images")
    REGION_BUCKET: str = os.getenv("REGION_BUCKET", "us-east-2")

    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = os.getenv("REDIS_PORT", 6379)
    REDIS_DB: int = os.getenv("REDIS_DB", 0)

    SECRET_KEY: str = os.getenv("SECRET_KEY")
    WRS_CLIENT_KEY: str = os.getenv("WRS_CLIENT_KEY")
    WRS_CLIENT_SECRET: str = os.getenv("WRS_CLIENT_SECRET")
    IS_SANDBOX: bool = os.getenv("IS_SANDBOX")
    AGENCY_WEB_URL: str = os.getenv("AGENCY_WEB_URL")
    SERVICE_WEB_URL: str = os.getenv("SERVICE_WEB_URL")
    APP_STORE_URL: str = os.getenv("APP_STORE_URL")
    GOOGLE_PLAY_URL: str = os.getenv("GOOGLE_PLAY_URL")
    NFC_ROOM_EXPIRE_MINUTES: int = os.getenv("NFC_ROOM_EXPIRE_MINUTES", 1)
    ALLOW_ORIGINS: str = os.getenv("ALLOW_ORIGINS", "")
    FIREBASE_CERTIFICATE: str = os.getenv("FIREBASE_CERTIFICATE", "")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    POSTGRES_USER: str = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD")
    POSTGRES_SERVER: str = os.getenv("POSTGRES_SERVER")
    POSTGRES_PORT: int = os.getenv("POSTGRES_PORT")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB")

    @computed_field()
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> MultiHostUrl:
        return MultiHostUrl.build(
            scheme="postgresql+psycopg2",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
            query="sslmode=require",
        )

    @computed_field()
    @property
    def allow_origin_list(self) -> list[str]:
        if not self.ALLOW_ORIGINS:
            return []
        return [origin.strip() for origin in self.ALLOW_ORIGINS.split(",")]


settings = Settings()
