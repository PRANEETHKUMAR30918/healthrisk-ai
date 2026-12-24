"""Application configuration via pydantic-settings."""
from typing import List
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "HealthRisk AI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Development fallback is intentionally rejected in production.
    SECRET_KEY: str = "dev-only-secret-key-not-for-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    DATABASE_URL: str = "sqlite+aiosqlite:///./healthrisk.db"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def fix_database_url(cls, v: str) -> str:
        if isinstance(v, str):
            if v.startswith("postgres://"):
                return v.replace("postgres://", "postgresql+asyncpg://", 1)
            if v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
                return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    MAX_FILE_SIZE_MB: int = 20
    UPLOAD_DIR: str = "uploads"
    RULES_DIR: str = "app/rules"

    MIN_HISTORY_COUNT: int = 3
    BASELINE_Z_THRESHOLD_MINOR: float = 1.0
    BASELINE_Z_THRESHOLD_MODERATE: float = 2.0
    BASELINE_Z_THRESHOLD_SIGNIFICANT: float = 3.0

    CONSISTENCY_W1: float = 0.4
    CONSISTENCY_W2: float = 0.4
    CONSISTENCY_W3: float = 0.2

    @model_validator(mode="after")
    def validate_production_security(self):
        if self.ENVIRONMENT.strip().lower() == "production":
            secret = self.SECRET_KEY.strip()
            if len(secret) < 32 or secret.startswith("dev-") or secret == "CHANGE_THIS_TO_A_RANDOM_SECRET_KEY_AT_LEAST_32_CHARS":
                raise ValueError("Production requires a unique SECRET_KEY of at least 32 characters.")
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production.")
            if self.CORS_ORIGINS.strip() == "*":
                raise ValueError("Wildcard CORS origins are not allowed in production.")
        return self


settings = Settings()
