"""Backend application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "SEEDS - Student Entrepreneurship and Education Development System"
    UNIVERSITY_NAME: str = "V.R. Siddhartha Deemed to be University"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    PORT: int = 8000

    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    JWT_SECRET_KEY: str = "change-this-to-a-long-random-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    REQUIRE_INSTITUTIONAL_EMAIL: bool = False
    INSTITUTIONAL_EMAIL_DOMAINS: str = "vrsec.ac.in,vrsiddhartha.ac.in"

    MONGODB_URL: str = ""
    MONGODB_URI: str = ""
    DATABASE_NAME: str = "seeds_database"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "seeds-incubation@vrsiddhartha.ac.in"
    SMTP_FROM_NAME: str = "SEEDS Campus Incubation Portal"
    SMTP_USE_TLS: bool = True

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    @property
    def mongodb_url(self) -> str:
        return self.MONGODB_URL or self.MONGODB_URI

    @property
    def cors_origins_list(self) -> List[str]:
        vercel_origins = {
            "https://seeds-nu-nine.vercel.app",
            "https://seeds-git-main-fff-c201.vercel.app",
            "https://seeds-gvph9dqns-fff-c201.vercel.app",
        }
        configured_origins = {self.FRONTEND_URL.strip(), *{
            origin.strip().rstrip("/")
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        }}
        return sorted({origin.rstrip("/") for origin in configured_origins if origin} | vercel_origins)

    @property
    def institutional_domains_list(self) -> List[str]:
        return [d.strip().lower() for d in self.INSTITUTIONAL_EMAIL_DOMAINS.split(",") if d.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
