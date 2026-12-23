from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_port: int

    discovery_batch_size: int = 100
    discovery_snapshot_date: str = "2026-11-01"

    google_cloud_project: str
    pagespeed_api_key: str = ""

    scheduler_enabled: bool = False
    scheduler_interval_minutes: int = Field(
        default=60, ge=1
    )
    scheduler_run_on_startup: bool = False

    pipeline_discovery_limit: int = Field(
        default=100, ge=1, le=500
    )
    pipeline_detection_limit: int = Field(
        default=100, ge=1, le=500
    )
    pipeline_analysis_limit: int = Field(
        default=30, ge=1, le=500
    )
    pipeline_contacts_limit: int = Field(
        default=100, ge=1, le=500
    )
    pipeline_scoring_limit: int = Field(
        default=500, ge=1, le=500
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()