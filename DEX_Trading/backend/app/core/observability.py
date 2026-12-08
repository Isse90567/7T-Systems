import logging

import sentry_sdk

logger = logging.getLogger(__name__)


def configure_sentry(dsn: str, environment: str, traces_sample_rate: float | None = None) -> None:
    if not dsn:
        return
    sentry_sdk.init(dsn=dsn, environment=environment, traces_sample_rate=traces_sample_rate)
    logger.info("Sentry configured")
