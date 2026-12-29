import asyncio
import contextlib
import logging
import secrets
from uuid import UUID

import asyncpg

from app.config import get_settings
from app.database import transaction
from app.jobs import registry
from app.jobs import service as jobs
from app.jobs.errors import Blocked, Outside, TryLater
from app.jobs.models import Job
from app.jobs.registry import LANE_LIMITS, Lane

logger = logging.getLogger(__name__)

POLL_SECONDS = 1.0
RENEW_SECONDS = 30.0
CLOCK_SECONDS = 60.0
LISTEN_RETRY_SECONDS = 5.0
BACKOFF_SECONDS = (30.0, 120.0, 600.0, 1800.0)
DEFAULT_TRY_LATER_SECONDS = 60.0
BLOCKED_WAIT_SECONDS = 300.0


def _retry_delay(attempts: int) -> float:
    index = max(0, min(attempts - 1, len(BACKOFF_SECONDS) - 1))
    factor = 0.8 + (secrets.randbelow(401) / 1000.0)
    return BACKOFF_SECONDS[index] * factor


def _listener_dsn() -> str:
    url = get_settings().database_url
    if url.startswith("postgresql+asyncpg://"):
        return "postgresql://" + url.removeprefix("postgresql+asyncpg://")
    return url


async def _renew_loop(
    job_id: UUID,
    token: str,
    work: asyncio.Task[None],
    hold_lost: asyncio.Event,
) -> None:
    while True:
        await asyncio.sleep(RENEW_SECONDS)
        try:
            async with transaction() as session:
                still_held = await jobs.renew(session, job_id, token)
        except Exception:
            logger.exception("job renew failed job_id=%s", job_id)
            continue
        if not still_held:
            logger.warning("job hold lost job_id=%s", job_id)
            hold_lost.set()
            work.cancel()
            return


async def _release_safely(
    job_id: UUID,
    token: str,
    *,
    refund_attempt: bool,
    delay_seconds: float | None = None,
    error: str | None = None,
) -> None:
    async with transaction() as session:
        await jobs.release(
            session,
            job_id,
            token,
            refund_attempt=refund_attempt,
            delay_seconds=delay_seconds,
            error=error,
        )


async def _execute_job(job: Job) -> None:
    token = job.held_by
    if token is None:
        return
    handler = registry.lookup(job.kind)
    if handler is None:
        async with transaction() as session:
            await jobs.stop(session, job.id, token, f"No handler for {job.kind}")
        logger.error("job stopped no handler job_id=%s kind=%s", job.id, job.kind)
        return

    hold_lost = asyncio.Event()
    work = asyncio.create_task(handler.function(job))
    renewer = asyncio.create_task(_renew_loop(job.id, token, work, hold_lost))
    try:
        await work
    except asyncio.CancelledError:
        renewer.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await renewer
        if hold_lost.is_set():
            logger.warning("job cancelled hold lost job_id=%s", job.id)
            return
        if not work.done():
            work.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await asyncio.shield(work)
        with contextlib.suppress(Exception):
            await asyncio.shield(_release_safely(job.id, token, refund_attempt=True))
        raise
    except TryLater as exc:
        delay = exc.after.total_seconds() if exc.after is not None else DEFAULT_TRY_LATER_SECONDS
        await _release_safely(job.id, token, refund_attempt=True, delay_seconds=max(0.0, delay))
        logger.warning("job deferred job_id=%s kind=%s delay=%.1f", job.id, job.kind, delay)
    except Blocked as exc:
        if handler.lane is Lane.NOW:
            async with transaction() as session:
                await jobs.stop(session, job.id, token, exc.reason)
            logger.error("job blocked job_id=%s kind=%s", job.id, job.kind)
        else:
            await _release_safely(
                job.id,
                token,
                refund_attempt=True,
                delay_seconds=BLOCKED_WAIT_SECONDS,
                error=exc.reason[:500],
            )
            logger.warning("job blocked deferred job_id=%s kind=%s", job.id, job.kind)
    except Outside as exc:
        message = f"{type(exc).__name__}: {exc}"
        if job.attempts >= jobs.MAX_ATTEMPTS:
            async with transaction() as session:
                await jobs.stop(session, job.id, token, message)
            logger.error("job stopped outside job_id=%s kind=%s", job.id, job.kind)
        else:
            delay = _retry_delay(job.attempts)
            await _release_safely(
                job.id,
                token,
                refund_attempt=False,
                delay_seconds=delay,
                error=message[:500],
            )
            logger.warning(
                "job retry outside job_id=%s kind=%s attempt=%d delay=%.1f",
                job.id,
                job.kind,
                job.attempts,
                delay,
            )
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        if job.attempts >= jobs.MAX_ATTEMPTS:
            async with transaction() as session:
                await jobs.stop(session, job.id, token, message)
            logger.exception("job stopped job_id=%s kind=%s", job.id, job.kind)
        else:
            delay = _retry_delay(job.attempts)
            await _release_safely(
                job.id,
                token,
                refund_attempt=False,
                delay_seconds=delay,
                error=message[:500],
            )
            logger.warning(
                "job retry job_id=%s kind=%s attempt=%d delay=%.1f",
                job.id,
                job.kind,
                job.attempts,
                delay,
            )
    else:
        async with transaction() as session:
            saved = await jobs.finish(session, job.id, token)
        if not saved:
            logger.warning("job finish skipped hold lost job_id=%s", job.id)
    finally:
        renewer.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await renewer


async def _run_lane(
    lane: Lane,
    limit: int,
    wake: asyncio.Event,
    stop: asyncio.Event,
) -> None:
    running: set[asyncio.Task[None]] = set()
    active_orgs: dict[UUID, int] = {}
    org_cap = max(1, limit // 2)

    def track_done(task: asyncio.Task[None], org_id: UUID | None) -> None:
        running.discard(task)
        if org_id is not None:
            remaining = active_orgs.get(org_id, 0) - 1
            if remaining <= 0:
                active_orgs.pop(org_id, None)
            else:
                active_orgs[org_id] = remaining
        wake.set()

    while not stop.is_set():
        wake.clear()
        while not stop.is_set() and len(running) < limit:
            busy_orgs = [org for org, count in active_orgs.items() if count >= org_cap]
            async with transaction() as session:
                job = await jobs.take(session, lane, busy_orgs=busy_orgs)
            if job is None:
                break
            org_id = job.organization_id
            if org_id is not None:
                active_orgs[org_id] = active_orgs.get(org_id, 0) + 1
            task = asyncio.create_task(_execute_job(job))
            running.add(task)
            task.add_done_callback(lambda done, org=org_id: track_done(done, org))

        if stop.is_set():
            break
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(wake.wait(), timeout=POLL_SECONDS)

    if running:
        _, pending = await asyncio.wait(running, timeout=60.0)
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)


async def _reclaim_loop(stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            async with transaction() as session:
                reclaimed = await jobs.reclaim_expired(session)
            if reclaimed:
                logger.warning("jobs reclaimed count=%d", reclaimed)
        except Exception:
            logger.exception("jobs reclaim failed")
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=POLL_SECONDS)


async def _clock_loop(stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            async with transaction() as session:
                added = await jobs.enqueue_clock_jobs(session)
            if added:
                logger.info("clock jobs added count=%d", added)
        except Exception:
            logger.exception("clock loop failed")
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=CLOCK_SECONDS)


async def _listen_loop(
    wakes: dict[Lane, asyncio.Event],
    stop: asyncio.Event,
) -> None:
    dsn = _listener_dsn()

    def on_notify(_conn: object, _pid: int, _channel: str, payload: str) -> None:
        try:
            lane = Lane(payload)
        except ValueError:
            for event in wakes.values():
                event.set()
            return
        wakes[lane].set()

    while not stop.is_set():
        connection: asyncpg.Connection | None = None
        try:
            conn = await asyncpg.connect(dsn)
            connection = conn
            await conn.add_listener(jobs.CHANNEL, on_notify)
            for event in wakes.values():
                event.set()
            while not stop.is_set() and not conn.is_closed():
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), timeout=POLL_SECONDS)
        except Exception:
            if not stop.is_set():
                logger.warning("jobs listener disconnected, reconnecting")
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), timeout=LISTEN_RETRY_SECONDS)
        finally:
            if connection is not None and not connection.is_closed():
                with contextlib.suppress(Exception):
                    await connection.close()


async def run(stop: asyncio.Event) -> None:
    wakes = {lane: asyncio.Event() for lane in LANE_LIMITS}
    tasks = [
        *(
            asyncio.create_task(_run_lane(lane, limit, wakes[lane], stop))
            for lane, limit in LANE_LIMITS.items()
        ),
        asyncio.create_task(_reclaim_loop(stop)),
        asyncio.create_task(_clock_loop(stop)),
        asyncio.create_task(_listen_loop(wakes, stop)),
    ]
    await asyncio.gather(*tasks)
