from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8", extra="ignore")

    service_name: str = "core-services"
    database_url: str = "postgresql+psycopg://spot_automation:spot_automation@localhost:5432/spot_automation"
    database_direct_url: str = ""

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwks_url: str = ""
    supabase_jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    encryption_key: str = ""

    bsc_rpc_url: str = ""
    bsc_usdt_contract: str = "0x55d398326f99059fF775485246999027B3197955"
    bsc_receiving_address: str = ""
    bsc_confirmations: int = 15

    cors_allow_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    metrics_token: str = ""
    log_level: str = "INFO"
    log_json: bool = True
    sentry_backend_dsn: str = ""
    sentry_environment: str = "development"
    sentry_traces_sample_rate: float | None = None


def parse_cors_origins(value: str) -> list[str]:
    return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
