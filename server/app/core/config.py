"""Application settings loaded from server/.env or environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "retainiq-api"
    environment: str = "development"
    port: int = 8000
    cors_origin: str = "http://localhost:5173"

    mongodb_uri: str = ""
    mongo_uri: str = ""
    mongodb_db_name: str = "retainiq"

    jwt_access_secret: str = ""
    jwt_refresh_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 7

    model_artifact_path: str = "artifacts/retainiq_baseline_v1.joblib"
    reference_stats_path: str = "artifacts/reference_stats.json"

    r2_endpoint: str = ""
    r2_bucket: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""

    llm_api_key: str = ""
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "openai/gpt-4o-mini"

    @property
    def db_uri(self) -> str:
        """Return whichever MongoDB connection string is configured."""
        return self.mongodb_uri or self.mongo_uri

    @property
    def cors_origins_list(self) -> list[str]:
        """Split comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origin.split(",") if origin.strip()]

    @property
    def r2_configured(self) -> bool:
        """Return True when all required Cloudflare R2 credentials are present."""
        return bool(
            self.r2_endpoint and self.r2_bucket and self.r2_access_key_id and self.r2_secret_access_key
        )


settings = Settings()
