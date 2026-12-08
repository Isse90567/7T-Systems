from fastapi import FastAPI, Header
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.core.config import get_settings, parse_cors_origins
from app.core.errors import (
    ApiError,
    UnauthorizedError,
    api_error_handler,
    request_validation_handler,
)
from app.core.logging import configure_logging
from app.core.metrics import registry
from app.core.observability import configure_sentry
from app.core.responses import success
from app.features.admin.routes import router as admin_router
from app.features.authentication.routes import router as auth_router
from app.features.automation.routes import router as automation_router
from app.features.exchanges.routes import router as exchanges_router
from app.features.notifications.routes import router as notifications_router
from app.features.subscriptions.routes import router as subscriptions_router
from app.features.trading.routes import router as trading_router
from app.features.users.routes import router as users_router

settings = get_settings()
configure_logging(settings.log_level, settings.log_json)
configure_sentry(settings)
app = FastAPI(title="7T API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_cors_origins(settings.cors_allow_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth_router,
    users_router,
    trading_router,
    automation_router,
    exchanges_router,
    subscriptions_router,
    notifications_router,
    admin_router,
):
    app.include_router(router)

app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(RequestValidationError, request_validation_handler)


@app.get("/health")
def health() -> Response:
    return success({"status": "OK", "trading_configured": settings.trading_enabled})


@app.get("/metrics")
def metrics(
    x_metrics_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> Response:
    token = x_metrics_token
    if token is None and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if settings.metrics_token and token != settings.metrics_token:
        raise UnauthorizedError("Invalid metrics token.")
    return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
