import asyncio
import logging
import signal

from app.core.config import get_settings
from app.features.discovery.service import discovery_loop

logging.basicConfig(level=get_settings().log_level)
logger = logging.getLogger(__name__)


async def main() -> None:
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop_event.set)
    logger.info("Discovery worker started")
    await discovery_loop(stop_event)
    logger.info("Discovery worker stopped")


if __name__ == "__main__":
    asyncio.run(main())
