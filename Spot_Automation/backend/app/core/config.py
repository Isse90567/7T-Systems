from functools import lru_cache
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://spot_automation:spot_automation@localhost:5432/spot_automation"
    database_direct_url: str = ""
    redis_url: str = "redis://localhost:6379/0"
    redis_key_prefix: str = "spot_automation:"
    redis_socket_connect_timeout_seconds: float = 2.0
    redis_socket_timeout_seconds: float = 2.0
    temporal_address: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "trading"
    temporal_api_key: str = ""
    temporal_tls: bool = False

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwks_url: str = ""
    supabase_jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    encryption_key: str = ""

    market_data_provider: str = "coinmarketcap"
    market_data_symbols: str = (
        "BTCUSDT,ETHUSDT,BNBUSDT,SOLUSDT,XRPUSDT,HYPEUSDT,LINKUSDT,LTCUSDT,TRXUSDT"
    )
    market_data_symbol_map: str = (
        "BTCUSDT:BTC,ETHUSDT:ETH,BNBUSDT:BNB,SOLUSDT:SOL,XRPUSDT:XRP,"
        "HYPEUSDT:HYPE,LINKUSDT:LINK,LTCUSDT:LTC,TRXUSDT:TRX"
    )
    market_data_timeframes: str = "4h,1h,15m,5m"
    market_data_lookback: int = 200
    market_data_freshness_stale_intervals: int = 3
    market_data_api_requests_per_minute: int = 60
    market_data_retry_max_attempts: int = 3
    market_data_retry_initial_seconds: float = 2.0
    market_data_zone_tolerance_pct: float = 0.25
    market_analysis_score_weights: str = (
        "ema:2,rsi:1,structure:2,support:2,resistance:1,pattern:2"
    )

    strategy_rule_version: str = "strategy-v2"
    decision_rule_version: str = "decision-v2"
    execution_rule_version: str = "execution-v2"
    live_trading_enabled: bool = False
    live_trading_verified: bool = False
    protection_method: str = "EXCHANGE_OCO"
    risk_per_trade_pct: float = 0.5
    max_open_risk_pct: float = 2.0
    max_open_positions: int = 3
    max_entry_deviation_pct: float = 0.25
    bearish_ema_gap_pct: float = 0.10
    bearish_rsi_drop_points: float = 3.0
    confirmation_expiry_candles: int = 3
    stop_loss_buffer_pct: float = 0.1
    min_risk_reward: float = 2.0
    min_trade_notional_usdt: float = 5.0
    ranking_weights: str = "quality:30,risk_reward:25,entry_distance:20,freshness:15,support:10"

    coinmarketcap_api_key: str = ""
    coinmarketcap_base_url: str = "https://api.coinmarketcap.com/data-api/v3"
    binance_api_key: str = ""
    binance_api_secret: str = ""
    binance_base_url: str = "https://api.binance.com"
    binance_use_testnet: bool = False
    binance_entry_fee: float = 0.001
    binance_exit_fee: float = 0.001
    estimated_entry_slippage: float = 0.0005
    estimated_exit_slippage: float = 0.0005

    bsc_rpc_url: str = ""
    bsc_usdt_contract: str = ""
    bsc_receiving_address: str = ""
    bsc_confirmations: int = 15
    cors_allow_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    core_services_url: str = "http://localhost:8100"
    metrics_token: str = ""
    log_level: str = "INFO"
    log_json: bool = True
    sentry_backend_dsn: str = ""
    sentry_environment: str = "development"
    sentry_traces_sample_rate: float | None = None

    @model_validator(mode="after")
    def validate_trading_settings(self) -> "Settings":
        if self.live_trading_enabled and not self.live_trading_verified:
            raise ValueError("live trading requires verified exchange-side protection")
        if self.protection_method != "EXCHANGE_OCO":
            raise ValueError("unsupported protection method")
        if not 0 < self.risk_per_trade_pct <= self.max_open_risk_pct <= 100:
            raise ValueError("risk limits are invalid")
        if self.max_open_positions < 1:
            raise ValueError("max_open_positions must be positive")
        if not 0 < self.max_entry_deviation_pct <= 100:
            raise ValueError("max_entry_deviation_pct is invalid")
        if self.bearish_ema_gap_pct < 0 or self.bearish_rsi_drop_points < 0:
            raise ValueError("bearish momentum thresholds cannot be negative")
        if self.confirmation_expiry_candles < 1:
            raise ValueError("confirmation_expiry_candles must be positive")
        if not 0 < self.stop_loss_buffer_pct <= 100:
            raise ValueError("stop_loss_buffer_pct is invalid")
        if self.min_risk_reward < 1:
            raise ValueError("min_risk_reward must be at least 1")
        if self.min_trade_notional_usdt <= 0:
            raise ValueError("min_trade_notional_usdt must be positive")
        weights = parse_weights(self.ranking_weights)
        if (
            not weights
            or any(weight < 0 for weight in weights.values())
            or sum(weights.values()) <= 0
        ):
            raise ValueError("ranking_weights must contain positive weights")
        return self

    @field_validator(
        "market_data_symbols", "market_data_timeframes", "market_analysis_score_weights"
    )
    @classmethod
    def validate_non_empty_csv(cls, value: str) -> str:
        if not parse_csv(value):
            raise ValueError("value must contain at least one item")
        return value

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
    def trading_enabled(self) -> bool:
        return bool(
            self.coinmarketcap_api_key
            and self.binance_api_key
            and self.binance_api_secret
            and self.supabase_jwt_secret
        )


def parse_cors_origins(value: str) -> list[str]:
    return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]


def parse_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_weights(value: str) -> dict[str, float]:
    weights: dict[str, float] = {}
    for item in parse_csv(value):
        name, separator, raw = item.partition(":")
        if not separator or not name:
            continue
        try:
            weights[name.strip()] = float(raw)
        except ValueError:
            continue
    return weights


def parse_symbol_map(value: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in parse_csv(value):
        symbol, separator, market_id = item.partition(":")
        if separator and symbol and market_id:
            mapping[symbol.strip()] = market_id.strip()
    return mapping


@lru_cache
def get_settings() -> Settings:
    return Settings()
