from functools import lru_cache
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    database_url: str = "postgresql+psycopg://dex_trading:dex_trading@127.0.0.1:55432/dex_trading"
    database_direct_url: str = ""
    redis_url: str = "redis://127.0.0.1:56379/0"
    redis_key_prefix: str = "dex_trading:"
    redis_socket_connect_timeout_seconds: float = 2.0
    redis_socket_timeout_seconds: float = 2.0
    temporal_address: str = "127.0.0.1:57233"
    temporal_namespace: str = "dex-trading"
    temporal_task_queue: str = "dex-trading"
    temporal_api_key: str = ""
    temporal_tls: bool = False

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwks_url: str = ""
    supabase_jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    dev_auth_token: str = ""
    dev_auth_user_id: str = "dev-user"

    binance_alpha_base_url: str = "https://www.binance.com"
    binance_alpha_token_list_path: str = (
        "/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list"
    )
    binance_alpha_ws_url: str = "wss://nbstream.binance.com/w3w/wsa/stream"
    binance_alpha_ws_streams: str = "came@allTokens@ticker24"
    binance_web3_base_url: str = "https://web3.binance.com"
    binance_web3_api_key: str = ""
    binance_web3_api_secret: str = ""
    solana_rpc_url: str = "https://api.mainnet-beta.solana.com"
    solana_chain_id: str = "CT_501"
    solana_native_mint: str = "So11111111111111111111111111111111111111112"
    solana_commitment: str = "confirmed"

    wallet_auth_secret: str = "change-me-in-production"
    approval_secret: str = "change-me-in-production"
    wallet_challenge_ttl_seconds: int = 300
    approval_token_ttl_seconds: int = 300

    live_trading_enabled: bool = False
    buy_amount_sol: float = 0.01
    max_slippage_percent: float = 1.0
    max_price_impact_percent: float = 10.0
    evaluation_ttl_seconds: int = 900
    discovery_poll_seconds: int = 60
    discovery_dedup_ttl_seconds: int = 604800
    discovery_ws_enabled: bool = True
    max_new_tokens_per_cycle: int = 20
    max_parallel_evaluations: int = 3
    transaction_monitor_interval_seconds: int = 5
    transaction_monitor_timeout_seconds: int = 900

    rule_version: str = "7t-dex-v1"
    min_liquidity_usd: float = 50_000
    min_volume_24h_usd: float = 100_000
    min_volume_1h_usd: float = 5_000
    min_liquidity_market_cap_ratio: float = 0.02
    min_holders: int = 300
    max_top_holder_pct: float = 25.0
    max_top10_holder_pct: float = 60.0
    max_dev_holder_pct: float = 5.0
    max_price_change_24h_pct: float = 100.0

    cors_allow_origins: str = "http://localhost:3001,http://127.0.0.1:3001"
    core_services_url: str = "http://localhost:8100"
    require_subscription: bool = False
    metrics_token: str = ""
    sentry_dsn: str = ""
    sentry_environment: str = "production"
    sentry_traces_sample_rate: float = 0.0
    log_level: str = "INFO"
    log_json: bool = True

    @model_validator(mode="after")
    def validate(self) -> "Settings":
        if self.buy_amount_sol <= 0:
            raise ValueError("buy_amount_sol must be positive")
        if not 0 < self.max_slippage_percent < 100:
            raise ValueError("max_slippage_percent must be between 0 and 100")
        if not 0 < self.max_price_impact_percent <= 100:
            raise ValueError("max_price_impact_percent must be between 0 and 100")
        if self.evaluation_ttl_seconds < 60:
            raise ValueError("evaluation_ttl_seconds must be at least 60")
        if self.discovery_poll_seconds < 5:
            raise ValueError("discovery_poll_seconds must be at least 5")
        if self.discovery_dedup_ttl_seconds < self.discovery_poll_seconds:
            raise ValueError("discovery_dedup_ttl_seconds must be at least discovery_poll_seconds")
        if self.max_new_tokens_per_cycle < 1:
            raise ValueError("max_new_tokens_per_cycle must be positive")
        if self.max_parallel_evaluations < 1:
            raise ValueError("max_parallel_evaluations must be positive")
        return self

    @property
    def alpha_ws_streams_list(self) -> list[str]:
        return [item.strip() for item in self.binance_alpha_ws_streams.split(",") if item.strip()]

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_allow_origins.split(",")
            if origin.strip()
        ]

    @property
    def web3_configured(self) -> bool:
        return bool(self.binance_web3_api_key and self.binance_web3_api_secret)

    @field_validator("redis_url")
    @classmethod
    def validate_redis_url(cls, value: str) -> str:
        url = value.strip()
        parsed = urlparse(url)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            raise ValueError("redis_url must be a redis:// or rediss:// URL with a host")
        return url

    @field_validator("redis_key_prefix")
    @classmethod
    def validate_redis_key_prefix(cls, value: str) -> str:
        prefix = value.strip()
        if not prefix:
            raise ValueError("redis_key_prefix must not be empty")
        return prefix if prefix.endswith(":") else f"{prefix}:"

    @field_validator("redis_socket_connect_timeout_seconds", "redis_socket_timeout_seconds")
    @classmethod
    def validate_redis_timeout(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("redis timeout must be positive")
        return value

    @property
    def auth_configured(self) -> bool:
        return bool(self.supabase_jwt_secret or self.supabase_jwks_url or self.dev_auth_token)


@lru_cache
def get_settings() -> Settings:
    return Settings()
