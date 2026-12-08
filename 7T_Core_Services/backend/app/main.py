from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings, parse_cors_origins
from app.core.errors import ApiError, api_error_handler, request_validation_handler
from app.core.logging import configure_logging
from app.core.observability import configure_sentry
from app.core.responses import success
from app.features.authentication.routes import router as auth_router
from app.features.catalog.routes import router as catalog_router
from app.features.payments.routes import router as payments_v1_router
from app.features.subscriptions.routes_v1 import router as subscriptions_v1_router
from app.features.entitlements.routes import router as entitlements_router
from app.features.subscriptions.compat_routes import router as subscriptions_compat_router
from app.shared.database.registry import Base
from app.shared.database.session import engine, SessionLocal
from app.features.catalog.service import seed_products

settings = get_settings()
configure_logging(settings.log_level, settings.log_json)
configure_sentry(settings)
app = FastAPI(title="7T Core Services API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_cors_origins(settings.cors_allow_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
for router in (auth_router, catalog_router, payments_v1_router, subscriptions_v1_router, entitlements_router, subscriptions_compat_router):
    app.include_router(router)
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(RequestValidationError, request_validation_handler)


@app.on_event("startup")
def _startup() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_products(db)
    finally:
        db.close()


@app.get("/health")
def health():
    return success({"status": "OK", "service": "core-services"})
