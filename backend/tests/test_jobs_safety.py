import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select, update

from app.database import transaction
from app.jobs import registry, runner, tasks
from app.jobs import service as jobs
from app.jobs.errors import Blocked, Outside
from app.jobs.models import Job
from app.jobs.registry import Lane


async def _clear_jobs(kind: str) -> None:
    async with transaction() as session:
        await session.execute(delete(Job).where(Job.kind == kind))


async def _get_job(job_id: UUID) -> Job:
    async with transaction() as session:
        result = await session.execute(select(Job).where(Job.id == job_id))
        return result.scalar_one()


async def _wait_for_state(job_id: UUID, state: str, seconds: float = 10.0) -> Job:
    async with asyncio.timeout(seconds):
        while True:
            job = await _get_job(job_id)
            if job.state == state:
                return job
            await asyncio.sleep(0.05)


async def test_lock_key_does_not_jump_ahead_of_a_locked_earlier_job() -> None:
    kind = f"test.lock_order.{uuid4().hex[:8]}"
    lock_key = f"order:{uuid4().hex[:8]}"
    base = datetime.now(UTC) - timedelta(seconds=10)

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        return None

    async with transaction() as session:
        first = await jobs.add(session, kind, run_at=base, lock_key=lock_key)
        await jobs.add(session, kind, run_at=base + timedelta(seconds=1), lock_key=lock_key)
        assert first is not None
        first_id = first.id

    async with transaction() as holder:
        await holder.execute(select(Job).where(Job.id == first_id).with_for_update())
        async with transaction() as other:
            jumped = await jobs.take(other, Lane.WRITE, busy_orgs=[])
            assert jumped is None

    await _clear_jobs(kind)


async def test_cancelled_job_finishes_cleanup_before_returning_to_waiting() -> None:
    kind = f"test.cancel.{uuid4().hex[:8]}"
    started = asyncio.Event()
    cleanup_done = asyncio.Event()
    release_cleanup = asyncio.Event()

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            await release_cleanup.wait()
            cleanup_done.set()

    async with transaction() as session:
        job = await jobs.add(session, kind)
        assert job is not None
        job_id = job.id

    async with transaction() as session:
        taken = await jobs.take(session, Lane.WRITE, busy_orgs=[])
        assert taken is not None
        assert taken.id == job_id

    exec_task = asyncio.create_task(runner._execute_job(taken))
    await asyncio.wait_for(started.wait(), timeout=5.0)

    exec_task.cancel()
    await asyncio.sleep(0.25)

    still_running = await _get_job(job_id)
    assert not cleanup_done.is_set()
    assert still_running.state == "running"

    release_cleanup.set()
    with contextlib.suppress(asyncio.CancelledError):
        await exec_task

    assert cleanup_done.is_set()
    requeued = await _get_job(job_id)
    assert requeued.state == "waiting"
    assert requeued.attempts == 0
    assert requeued.held_by is None
    await _clear_jobs(kind)


async def test_blocked_stops_in_now_lane_and_defers_in_other_lanes() -> None:
    now_kind = f"test.blocked_now.{uuid4().hex[:8]}"
    mail_kind = f"test.blocked_mail.{uuid4().hex[:8]}"

    @registry.handles(now_kind, lane=Lane.NOW)
    async def handle_now(job: Job) -> None:
        raise Blocked("bad api key")

    @registry.handles(mail_kind, lane=Lane.MAIL)
    async def handle_mail(job: Job) -> None:
        raise Blocked("bad api key")

    async with transaction() as session:
        now_job = await jobs.add(session, now_kind)
        mail_job = await jobs.add(session, mail_kind)
        assert now_job is not None
        assert mail_job is not None

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        stopped = await _wait_for_state(now_job.id, "stopped")
        deferred = await _get_job(mail_job.id)
        async with asyncio.timeout(5.0):
            while deferred.error is None:
                await asyncio.sleep(0.05)
                deferred = await _get_job(mail_job.id)
    finally:
        stop.set()
        await worker

    assert stopped.attempts == 1
    assert stopped.error == "bad api key"
    assert deferred.state == "waiting"
    assert deferred.attempts == 0
    assert deferred.error == "bad api key"
    assert deferred.run_at > datetime.now(UTC) + timedelta(minutes=4)
    await _clear_jobs(now_kind)
    await _clear_jobs(mail_kind)


async def test_outside_retries_and_stops_after_five_attempts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(runner, "BACKOFF_SECONDS", (0.01,))
    monkeypatch.setattr(runner, "POLL_SECONDS", 0.05)
    kind = f"test.outside.{uuid4().hex[:8]}"
    calls = 0

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        nonlocal calls
        calls += 1
        raise Outside("timeout")

    async with transaction() as session:
        job = await jobs.add(session, kind)
        assert job is not None

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        stopped = await _wait_for_state(job.id, "stopped")
    finally:
        stop.set()
        await worker

    assert calls == 5
    assert stopped.attempts == 5
    assert stopped.error is not None
    assert "timeout" in stopped.error
    await _clear_jobs(kind)


async def test_expired_hold_at_max_attempts_stops_instead_of_requeueing() -> None:
    kind = f"test.max_reclaim.{uuid4().hex[:8]}"

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        return None

    async with transaction() as session:
        job = await jobs.add(session, kind)
        assert job is not None
        job_id = job.id
        await session.execute(
            update(Job)
            .where(Job.id == job_id)
            .values(
                state="running",
                attempts=jobs.MAX_ATTEMPTS,
                held_by="dead-worker",
                held_until=func.now() - timedelta(seconds=5),
            )
        )

    async with transaction() as session:
        reclaimed = await jobs.reclaim_expired(session)
        assert reclaimed >= 1

    stopped = await _get_job(job_id)
    assert stopped.state == "stopped"
    assert stopped.held_by is None
    assert stopped.held_until is None
    assert stopped.error == "Hold expired"
    await _clear_jobs(kind)


async def test_clean_deletes_only_done_jobs_older_than_30_days() -> None:
    kind = f"test.clean_target.{uuid4().hex[:8]}"

    @registry.handles(kind, lane=Lane.PLAN)
    async def handle(job: Job) -> None:
        return None

    async with transaction() as session:
        old_done = await jobs.add(session, kind)
        recent_done = await jobs.add(session, kind)
        old_stopped = await jobs.add(session, kind)
        assert old_done is not None
        assert recent_done is not None
        assert old_stopped is not None
        await session.execute(
            update(Job)
            .where(Job.id == old_done.id)
            .values(state="done", finished_at=func.now() - timedelta(days=31))
        )
        await session.execute(
            update(Job)
            .where(Job.id == recent_done.id)
            .values(state="done", finished_at=func.now() - timedelta(days=2))
        )
        await session.execute(
            update(Job)
            .where(Job.id == old_stopped.id)
            .values(state="stopped", finished_at=func.now() - timedelta(days=40))
        )

    async with transaction() as session:
        marker = await jobs.add(session, jobs.CLEAN_KIND)
        assert marker is not None

    await tasks.clean_old_jobs(marker)

    async with transaction() as session:
        remaining = {
            row for row in (await session.execute(select(Job.id).where(Job.kind == kind))).scalars()
        }

    assert old_done.id not in remaining
    assert recent_done.id in remaining
    assert old_stopped.id in remaining
    await _clear_jobs(kind)
    await _clear_jobs(jobs.CLEAN_KIND)


async def test_renew_extends_hold_and_cancels_work_when_hold_lost(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(runner, "RENEW_SECONDS", 0.05)
    kind = f"test.renew.{uuid4().hex[:8]}"
    started = asyncio.Event()
    renewed_seen = asyncio.Event()

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        started.set()
        await asyncio.Event().wait()

    async with transaction() as session:
        job = await jobs.add(session, kind)
        assert job is not None
        job_id = job.id

    async with transaction() as session:
        taken = await jobs.take(session, Lane.WRITE, busy_orgs=[])
        assert taken is not None
        assert taken.held_by is not None
        await session.execute(
            update(Job).where(Job.id == job_id).values(held_until=func.now() + timedelta(seconds=5))
        )

    exec_task = asyncio.create_task(runner._execute_job(taken))
    await asyncio.wait_for(started.wait(), timeout=5.0)

    async with asyncio.timeout(5.0):
        while not renewed_seen.is_set():
            current = await _get_job(job_id)
            if current.held_until is not None and current.held_until > datetime.now(
                UTC
            ) + timedelta(minutes=1):
                renewed_seen.set()
            else:
                await asyncio.sleep(0.02)

    async with transaction() as session:
        await session.execute(update(Job).where(Job.id == job_id).values(held_by="other-worker"))

    await asyncio.wait_for(exec_task, timeout=5.0)
    stolen = await _get_job(job_id)
    assert stolen.state == "running"
    assert stolen.held_by == "other-worker"
    await _clear_jobs(kind)


async def test_push_back_does_not_overwrite_running_or_done_job() -> None:
    kind = f"test.push_back.{uuid4().hex[:8]}"
    once_key = f"pb:{uuid4().hex[:8]}"

    @registry.handles(kind, lane=Lane.PLAN)
    async def handle(job: Job) -> None:
        return None

    async with transaction() as session:
        first = await jobs.push_back(
            session,
            kind,
            once_key=once_key,
            payload={"v": 1},
            run_at=datetime.now(UTC) + timedelta(minutes=5),
        )
        assert first is not None
        await session.execute(update(Job).where(Job.id == first.id).values(state="running"))

    async with transaction() as session:
        skipped = await jobs.push_back(
            session,
            kind,
            once_key=once_key,
            payload={"v": 2},
            run_at=datetime.now(UTC) + timedelta(minutes=20),
        )
        assert skipped is None

    unchanged = await _get_job(first.id)
    assert unchanged.state == "running"
    assert unchanged.payload == {"v": 1}

    async with transaction() as session:
        await session.execute(update(Job).where(Job.id == first.id).values(state="done"))

    async with transaction() as session:
        skipped_done = await jobs.push_back(
            session,
            kind,
            once_key=once_key,
            payload={"v": 3},
            run_at=datetime.now(UTC) + timedelta(minutes=30),
        )
        assert skipped_done is None

    done_row = await _get_job(first.id)
    assert done_row.state == "done"
    assert done_row.payload == {"v": 1}
    await _clear_jobs(kind)


async def test_a_worker_goes_on_after_the_database_was_away(
    allow_connections: Callable[[bool], Awaitable[None]],
) -> None:
    kind = f"test.outage.{uuid4().hex[:8]}"

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        return None

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        await asyncio.sleep(0.5)
        await allow_connections(False)
        try:
            await asyncio.sleep(2.5)
            survived = not worker.done()
        finally:
            await allow_connections(True)
        assert survived
        async with transaction() as session:
            job = await jobs.add(session, kind)
            assert job is not None
        await _wait_for_state(job.id, "done")
    finally:
        stop.set()
        await worker
    await _clear_jobs(kind)
