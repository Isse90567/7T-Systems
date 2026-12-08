import sys
import types

import pytest

from app.core.config import Settings
from app.core.observability import configure_sentry


def test_configure_sentry_noops_without_dsn() -> None:
    configure_sentry(Settings(sentry_backend_dsn=""))


def test_configure_sentry_initializes_with_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, object]] = []

    fake_sdk = types.ModuleType("sentry_sdk")
    fake_sdk.init = lambda **kwargs: calls.append(kwargs)
    fake_integrations = types.ModuleType("sentry_sdk.integrations")
    fake_fastapi = types.ModuleType("sentry_sdk.integrations.fastapi")
    fake_starlette = types.ModuleType("sentry_sdk.integrations.starlette")
    fake_fastapi.FastApiIntegration = lambda: "fastapi"
    fake_starlette.StarletteIntegration = lambda: "starlette"
    fake_sdk.integrations = fake_integrations

    monkeypatch.setitem(sys.modules, "sentry_sdk", fake_sdk)
    monkeypatch.setitem(sys.modules, "sentry_sdk.integrations", fake_integrations)
    monkeypatch.setitem(sys.modules, "sentry_sdk.integrations.fastapi", fake_fastapi)
    monkeypatch.setitem(sys.modules, "sentry_sdk.integrations.starlette", fake_starlette)

    configure_sentry(Settings(sentry_backend_dsn="https://public@example.invalid/1"))
    configure_sentry(
        Settings(
            sentry_backend_dsn="https://public@example.invalid/1",
            sentry_environment="production",
            sentry_traces_sample_rate=None,
        )
    )

    assert calls[0]["traces_sample_rate"] == 1.0
    assert calls[1]["traces_sample_rate"] == 0.1
    assert calls[0]["data_collection"] == {
        "user_info": False,
        "stack_frame_variables": False,
    }
