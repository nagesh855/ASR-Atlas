from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = Field(
        default="postgresql+psycopg://asr_atlas:change_me@localhost:5432/asr_atlas",
        validation_alias="DATABASE_URL",
    )
    test_database_url: str = Field(
        default="postgresql+psycopg://asr_atlas:change_me@localhost:5432/asr_atlas_test",
        validation_alias="TEST_DATABASE_URL",
    )
    db_pool_size: int = Field(default=10, validation_alias="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=20, validation_alias="DB_MAX_OVERFLOW")
    db_pool_pre_ping: bool = Field(default=True, validation_alias="DB_POOL_PRE_PING")
    allowed_origins: list[str] = Field(
        default=["http://localhost:5173"],
        validation_alias="ALLOWED_ORIGINS",
    )
    jwt_secret_key: str = Field(
        default="development-only-change-before-production",
        validation_alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    access_token_minutes: int = Field(default=15, validation_alias="ACCESS_TOKEN_MINUTES")
    refresh_token_days: int = Field(default=7, validation_alias="REFRESH_TOKEN_DAYS")
    password_reset_minutes: int = Field(
        default=30, validation_alias="PASSWORD_RESET_MINUTES"
    )
    password_reset_return_token: bool = Field(
        default=False, validation_alias="PASSWORD_RESET_RETURN_TOKEN"
    )
    failed_login_limit: int = Field(default=5, validation_alias="FAILED_LOGIN_LIMIT")
    account_lock_minutes: int = Field(default=15, validation_alias="ACCOUNT_LOCK_MINUTES")
    login_rate_limit_per_minute: int = Field(
        default=10, validation_alias="LOGIN_RATE_LIMIT_PER_MINUTE"
    )
    smtp_host: str | None = Field(default=None, validation_alias="SMTP_HOST")
    smtp_port: int = Field(default=587, validation_alias="SMTP_PORT")
    smtp_username: str | None = Field(default=None, validation_alias="SMTP_USERNAME")
    smtp_password: str | None = Field(default=None, validation_alias="SMTP_PASSWORD")
    smtp_from: str = Field(
        default="no-reply@asr-atlas.local", validation_alias="SMTP_FROM"
    )
    password_reset_base_url: str = Field(
        default="http://localhost:5173/reset-password",
        validation_alias="PASSWORD_RESET_BASE_URL",
    )
    inspection_storage_dir: str = Field(
        default="./private_storage/inspections",
        validation_alias="INSPECTION_STORAGE_DIR",
    )
    storage_backend: str = Field(default="local", validation_alias="STORAGE_BACKEND")
    s3_endpoint_url: str | None = Field(default=None, validation_alias="S3_ENDPOINT_URL")
    s3_bucket: str | None = Field(default=None, validation_alias="S3_BUCKET")
    s3_region: str = Field(default="ap-south-1", validation_alias="S3_REGION")
    s3_access_key: str | None = Field(default=None, validation_alias="S3_ACCESS_KEY")
    s3_secret_key: str | None = Field(default=None, validation_alias="S3_SECRET_KEY")
    s3_addressing_style: str = Field(default="path", validation_alias="S3_ADDRESSING_STYLE")
    signed_url_seconds: int = Field(default=300, validation_alias="SIGNED_URL_SECONDS")
    environment: str = Field(default="development", validation_alias="ENVIRONMENT")
    gemini_approved: bool = Field(default=False, validation_alias="GEMINI_APPROVED")
    gemini_api_key: str | None = Field(default=None, validation_alias="GEMINI_API_KEY")
    gemini_model: str = Field(
        default="gemini-2.0-flash", validation_alias="GEMINI_MODEL"
    )
    gemini_endpoint: str = Field(
        default="https://generativelanguage.googleapis.com/v1beta/models",
        validation_alias="GEMINI_ENDPOINT",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", validation_alias="REDIS_URL")
    redis_channel: str = Field(default="asr_atlas_events", validation_alias="REDIS_CHANNEL")
    celery_broker_url: str = Field(
        default="redis://localhost:6379/1", validation_alias="CELERY_BROKER_URL"
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/2", validation_alias="CELERY_RESULT_BACKEND"
    )
    celery_task_always_eager: bool = Field(
        default=False, validation_alias="CELERY_TASK_ALWAYS_EAGER"
    )
    gemini_live_approved: bool = Field(
        default=False, validation_alias="GEMINI_LIVE_APPROVED"
    )
    gemini_live_api_key: str | None = Field(
        default=None, validation_alias="GEMINI_LIVE_API_KEY"
    )
    gemini_live_ws_url: str | None = Field(
        default=None, validation_alias="GEMINI_LIVE_WS_URL"
    )
    gemini_live_model: str = Field(
        default="gemini-live-2.5-flash-native-audio",
        validation_alias="GEMINI_LIVE_MODEL",
    )
    voice_session_minutes: int = Field(
        default=30, validation_alias="VOICE_SESSION_MINUTES"
    )

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.environment == "production":
            if (
                not self.jwt_secret_key
                or len(self.jwt_secret_key) < 32
                or self.jwt_secret_key == "development-only-change-before-production"
            ):
                raise ValueError(
                    "JWT_SECRET_KEY must be a random value of at least 32 characters in production"
                )
            if self.gemini_live_approved and (
                not self.gemini_live_api_key or not self.gemini_live_ws_url
            ):
                raise ValueError(
                    "GEMINI_LIVE_API_KEY and GEMINI_LIVE_WS_URL are required when Gemini Live is approved"
                )
            if self.gemini_approved and not self.gemini_api_key:
                raise ValueError("GEMINI_API_KEY is required when Gemini Vision is approved")
            if self.storage_backend == "local":
                raise ValueError("Local storage is not allowed in production")
            if self.storage_backend == "s3" and (
                not self.s3_bucket or not self.s3_access_key or not self.s3_secret_key
            ):
                raise ValueError("S3_BUCKET, S3_ACCESS_KEY and S3_SECRET_KEY are required in production")
            if not self.smtp_host or not self.smtp_from:
                raise ValueError("SMTP_HOST and SMTP_FROM are required in production")
            if self.password_reset_return_token:
                raise ValueError("PASSWORD_RESET_RETURN_TOKEN must be false in production")
            if self.allowed_origins == ["http://localhost:5173"]:
                raise ValueError("Production allowed origins must not use localhost")
        return self
@lru_cache
def get_settings() -> Settings:
    return Settings()
