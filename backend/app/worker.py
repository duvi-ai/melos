import asyncio
import logging
import signal

from app.clients import redis, sentry
from app.database import engine
from app.jobs import registry, runner

logger = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    sentry.start("worker")
    registry.load_handlers()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()

    def request_stop() -> None:
        if not stop.is_set():
            logger.info("worker stopping")
            stop.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, request_stop)
        except NotImplementedError:
            signal.signal(sig, lambda *_: loop.call_soon_threadsafe(request_stop))

    logger.info("worker started")
    try:
        await runner.run(stop)
    finally:
        await redis.close()
        await engine.dispose()
        logger.info("worker stopped")


if __name__ == "__main__":
    asyncio.run(main())
