from typing import Any

from app.core.config import Settings


def configure_sentry(settings: Settings) -> None:
    if not settings.sentry_backend_dsn:
        return

    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.starlette import StarletteIntegration

    traces_sample_rate = settings.sentry_traces_sample_rate
    if traces_sample_rate is None:
        traces_sample_rate = 0.1 if settings.sentry_environment == "production" else 1.0

    options: dict[str, Any] = {
        "dsn": settings.sentry_backend_dsn,
        "environment": settings.sentry_environment,
        "traces_sample_rate": traces_sample_rate,
        "integrations": [StarletteIntegration(), FastApiIntegration()],
        "data_collection": {"user_info": False, "stack_frame_variables": False},
        "max_request_body_size": "never",
    }
    sentry_sdk.init(**options)
