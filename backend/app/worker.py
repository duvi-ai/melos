import asyncio
import logging
import signal
from importlib import import_module
from pathlib import Path

from app.database import engine
from app.events import service as events
from app.jobs import runner

logger = logging.getLogger(__name__)
APP = Path(__file__).parent


def load_tasks() -> None:
    for path in sorted(APP.glob("*/tasks.py")):
        import_module(f"app.{path.parent.name}.tasks")


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    load_tasks()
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
        await events.close()
        await engine.dispose()
        logger.info("worker stopped")


if __name__ == "__main__":
    asyncio.run(main())
