import asyncio
import contextlib
import logging
import secrets
import tempfile
from pathlib import Path
from uuid import UUID

from app.database import listen, transaction
from app.jobs import registry
from app.jobs import service as jobs
from app.jobs.errors import Blocked, Final, TryLater
from app.jobs.models import Job
from app.jobs.registry import LANE_LIMITS, LANE_TRIES, Lane

logger = logging.getLogger(__name__)

POLL_SECONDS = 1.0
RENEW_SECONDS = 30.0
CLOCK_SECONDS = 60.0
LISTEN_RETRY_SECONDS = 5.0
BACKOFF_SECONDS = (30.0, 120.0, 600.0, 1800.0)
NOW_BACKOFF_SECONDS = 2.0
DEFAULT_TRY_LATER_SECONDS = 60.0
BLOCKED_WAIT_SECONDS = 300.0
ALIVE_FILE = Path(tempfile.gettempdir()) / "worker-alive"


def _retry_delay(lane: Lane, attempts: int) -> float:
    if lane is Lane.NOW:
        return NOW_BACKOFF_SECONDS
    index = max(0, min(attempts - 1, len(BACKOFF_SECONDS) - 1))
    factor = 0.8 + (secrets.randbelow(401) / 1000.0)
    return BACKOFF_SECONDS[index] * factor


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
    job: Job,
    token: str,
    *,
    refund_attempt: bool,
    delay_seconds: float | None = None,
    error: str | None = None,
) -> None:
    async with transaction() as session:
        await jobs.release(
            session,
            job,
            token,
            refund_attempt=refund_attempt,
            delay_seconds=delay_seconds,
            error=error,
        )


async def _stop(job: Job, token: str, error: str) -> None:
    async with transaction() as session:
        await jobs.stop(session, job, token, error)


async def _retry_or_stop(job: Job, token: str, lane: Lane, error: Exception) -> None:
    message = f"{type(error).__name__}: {error}"
    if isinstance(error, Final) or job.attempts >= LANE_TRIES[lane]:
        await _stop(job, token, message)
        level = logging.WARNING if isinstance(error, TryLater) else logging.ERROR
        logger.log(level, "job stopped job_id=%s kind=%s", job.id, job.kind, exc_info=error)
        return
    delay = _retry_delay(lane, job.attempts)
    await _release_safely(
        job, token, refund_attempt=False, delay_seconds=delay, error=message[:500]
    )
    logger.warning(
        "job retry job_id=%s kind=%s attempt=%d delay=%.1f", job.id, job.kind, job.attempts, delay
    )


async def _execute_job(job: Job) -> None:
    token = job.held_by
    if token is None:
        return
    handler = registry.lookup(job.kind)
    if handler is None:
        await _stop(job, token, f"No handler for {job.kind}")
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
            await asyncio.shield(_release_safely(job, token, refund_attempt=True))
        raise
    except TryLater as exc:
        if handler.lane is Lane.NOW:
            await _retry_or_stop(job, token, handler.lane, exc)
            return
        delay = exc.after.total_seconds() if exc.after is not None else DEFAULT_TRY_LATER_SECONDS
        await _release_safely(job, token, refund_attempt=True, delay_seconds=max(0.0, delay))
        logger.warning("job deferred job_id=%s kind=%s delay=%.1f", job.id, job.kind, delay)
    except Blocked as exc:
        if handler.lane is Lane.NOW:
            await _stop(job, token, exc.reason)
            logger.error("job blocked job_id=%s kind=%s", job.id, job.kind)
        else:
            await _release_safely(
                job,
                token,
                refund_attempt=True,
                delay_seconds=BLOCKED_WAIT_SECONDS,
                error=exc.reason[:500],
            )
            logger.warning("job blocked deferred job_id=%s kind=%s", job.id, job.kind)
    except Exception as exc:
        await _retry_or_stop(job, token, handler.lane, exc)
    else:
        async with transaction() as session:
            await jobs.finish(session, job.id, token)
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
            try:
                async with transaction() as session:
                    job = await jobs.take(session, lane, busy_orgs=busy_orgs)
            except Exception:
                logger.exception("jobs take failed lane=%s", lane)
                break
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
            ALIVE_FILE.touch()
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
    def wake(payload: str) -> None:
        try:
            lane = Lane(payload)
        except ValueError:
            for event in wakes.values():
                event.set()
            return
        wakes[lane].set()

    while not stop.is_set():
        try:
            async with listen(jobs.CHANNEL, wake) as connection:
                for event in wakes.values():
                    event.set()
                while not stop.is_set() and not connection.is_closed():
                    with contextlib.suppress(TimeoutError):
                        await asyncio.wait_for(stop.wait(), timeout=POLL_SECONDS)
        except Exception:
            if not stop.is_set():
                logger.warning("jobs listener disconnected, reconnecting")
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), timeout=LISTEN_RETRY_SECONDS)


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
