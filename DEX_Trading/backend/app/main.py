import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.core.config import get_settings
from app.core.errors import ApiError, api_error_handler, request_validation_handler
from app.core.observability import configure_sentry
from app.features.trading.routes import router as trading_router

settings = get_settings()
logging.basicConfig(level=settings.log_level)
configure_sentry(
    settings.sentry_dsn, settings.sentry_environment, settings.sentry_traces_sample_rate
)

app = FastAPI(
    title="7T DEX Trading API",
    version="1.0.0",
    description="7T-managed Binance Alpha discovery and Solana DEX execution.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(RequestValidationError, request_validation_handler)
app.include_router(trading_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "dex-trading"}


@app.get("/ready")
def ready() -> dict:
    return {
        "status": "ok",
        "web3_configured": settings.web3_configured,
        "live_trading_enabled": settings.live_trading_enabled,
    }


@app.get("/metrics")
def metrics(request: Request) -> Response:
    if settings.metrics_token:
        if request.headers.get("authorization") != f"Bearer {settings.metrics_token}":
            return JSONResponse(status_code=401, content={"success": False})
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
