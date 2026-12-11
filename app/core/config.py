
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Online Store"
    APP_DEBUG: bool = True

    DATABASE_URL: str

    SESSION_SECRET: str
    SESSION_MAX_AGE: int = 28800
    SESSION_HTTPS_ONLY: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
