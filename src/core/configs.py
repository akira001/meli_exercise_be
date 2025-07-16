import os

from pydantic import computed_field
from pydantic_core import MultiHostUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ACCESS_TOKEN_EXPIRE_MINUTES: int = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 500)
    REFRESH_TOKEN_EXPIRE_DAY: int = os.getenv("REFRESH_TOKEN_EXPIRE_DAY", 1)
    ALGORITHM: str = "HS256"

    SECRET_KEY: str = os.getenv("SECRET_KEY")
    WRS_CLIENT_KEY: str = os.getenv("WRS_CLIENT_KEY")
    WRS_CLIENT_SECRET: str = os.getenv("WRS_CLIENT_SECRET")
    IS_SANDBOX: bool = os.getenv("IS_SANDBOX")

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
            # query="sslmode=require",
        )


settings = Settings()
