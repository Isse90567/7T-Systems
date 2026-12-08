import json
import logging
from typing import Any

import redis

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

TTL_SECONDS = {
    "ohlcv_run": 3600,
}

_client: redis.Redis | None = None
_client_url: str | None = None


def _get_client(settings: Settings) -> redis.Redis:
    global _client, _client_url
    if _client is None or _client_url != settings.redis_url:
        _client = redis.from_url(
            settings.redis_url,
            decode_responses=False,
            socket_connect_timeout=settings.redis_socket_connect_timeout_seconds,
            socket_timeout=settings.redis_socket_timeout_seconds,
            health_check_interval=30,
        )
        _client_url = settings.redis_url
    return _client


class RedisCache:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def key(self, kind: str, *parts: str) -> str:
        prefix = self.settings.redis_key_prefix
        suffix = ":".join((kind, *parts)) if parts else kind
        return f"{prefix}v2:{suffix}"

    def get(self, key: str) -> Any | None:
        try:
            value = _get_client(self.settings).get(key)
        except redis.RedisError as exc:
            logger.warning(
                "Redis read failed",
                extra={"context": {"key": key, "error": type(exc).__name__}},
            )
            return None
        if value is None:
            return None
        try:
            return json.loads(value)
        except Exception as exc:
            logger.warning(
                "Redis payload decode failed",
                extra={"context": {"key": key, "error": type(exc).__name__}},
            )
            return None

    def set(self, key: str, value: Any, kind: str) -> bool:
        ttl = TTL_SECONDS.get(kind)
        if ttl is None:
            raise KeyError(f"No TTL configured for cache kind: {kind}")
        try:
            payload = json.dumps(value, default=str).encode()
            _get_client(self.settings).setex(key, ttl, payload)
            return True
        except (redis.RedisError, TypeError, ValueError) as exc:
            logger.warning(
                "Redis write failed",
                extra={"context": {"key": key, "kind": kind, "error": type(exc).__name__}},
            )
            return False
