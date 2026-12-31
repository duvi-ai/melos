import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select, update

from app.database import AsyncSession, transaction
from app.jobs import registry, runner
from app.jobs import service as jobs
from app.jobs.errors import Blocked, Final, HoldLost, Outside, TryLater
from app.jobs.models import Job
from app.jobs.registry import Lane
from app.organizations import repository as orgs_repo
from app.organizations import service as orgs
from app.users import service as users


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


async def test_a_failing_now_job_gets_one_quick_retry_and_can_be_started_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(runner, "NOW_BACKOFF_SECONDS", 0.01)
    monkeypatch.setattr(runner, "POLL_SECONDS", 0.05)
    kind = f"test.now.{uuid4().hex[:8]}"
    told: list[UUID] = []
    errors: list[Exception | None] = [
        TryLater(timedelta(hours=1)),
        Outside("timeout"),
        Final("refused"),
        None,
    ]

    async def tell(_: AsyncSession, job: Job) -> None:
        told.append(job.id)

    @registry.handles(kind, lane=Lane.NOW, on_stop=tell)
    async def handle(job: Job) -> None:
        error = errors.pop(0)
        if error is not None:
            raise error

    async with transaction() as session:
        organization_id = (
            await orgs_repo.create_organization(session, name="A", time_zone="UTC")
        ).id
        job = await jobs.add(session, kind, organization_id=organization_id, once_key=kind)
        assert job is not None

    async def start_again() -> bool:
        async with transaction() as session:
            return await jobs.restart(session, organization_id, kind)

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        assert (await _wait_for_state(job.id, "stopped")).attempts == 2
        async with transaction() as session:
            assert await jobs.list_stopped(session, organization_id, [kind]) == {kind}
            assert await jobs.list_stopped(session, uuid4(), [kind]) == set()

        assert await start_again()
        assert (await _wait_for_state(job.id, "stopped")).attempts == 1

        assert await start_again()
        await _wait_for_state(job.id, "done")
        assert not await start_again()
    finally:
        stop.set()
        await worker

    assert told == [job.id, job.id]
    await _clear_jobs(kind)


async def test_expired_hold_at_max_attempts_stops_instead_of_requeueing() -> None:
    kind = f"test.max_reclaim.{uuid4().hex[:8]}"
    told: list[UUID] = []

    async def tell(_: AsyncSession, job: Job) -> None:
        told.append(job.id)

    @registry.handles(kind, lane=Lane.WRITE, on_stop=tell)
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
                attempts=registry.LANE_TRIES[Lane.WRITE],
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
    assert told == [job_id]
    await _clear_jobs(kind)


async def test_a_waiting_try_is_told_and_can_start_now() -> None:
    kind = f"test.waits.{uuid4().hex[:8]}"
    told = asyncio.Event()
    async with transaction() as session:
        people = [
            await users.create_if_missing(session, f"waits-{uuid4().hex[:8]}@example.com")
            for _ in range(2)
        ]
        ours, theirs = [
            (await orgs.create_organization(session, person, name="Waits"))[0].id
            for person in people
        ]

    async def tell(_: AsyncSession, job: Job) -> None:
        assert job.kind == kind
        told.set()

    @registry.handles(kind, lane=Lane.PLAN, on_wait=tell)
    async def handle(job: Job) -> None:
        assert job.held_by is not None
        async with transaction() as session:
            await jobs.add_to_payload(session, job.id, job.held_by, {"seen": job.attempts})
        if job.attempts == 1:
            raise Outside("timeout")

    async with transaction() as session:
        job = await jobs.add(session, kind, organization_id=ours, payload={"id": 1}, once_key=kind)
        assert job is not None

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        async with asyncio.timeout(10):
            await told.wait()
        waiting = await _wait_for_state(job.id, "waiting")
        assert waiting.payload == {"id": 1, "seen": 1}
        assert waiting.run_at > datetime.now(UTC) + timedelta(seconds=10)
        async with transaction() as session:
            assert not await jobs.start_now(session, theirs, kind)
        async with transaction() as session:
            assert await jobs.start_now(session, ours, kind)
        done = await _wait_for_state(job.id, "done")
    finally:
        stop.set()
        await worker

    assert done.payload == {"id": 1, "seen": 2}
    async with transaction() as session:
        assert not await jobs.start_now(session, ours, kind)
    with pytest.raises(HoldLost):
        async with transaction() as session:
            await jobs.add_to_payload(session, job.id, "someone else", {"seen": 3})
    await _clear_jobs(kind)
