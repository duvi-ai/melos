import asyncio
import contextlib
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select, update

from app.database import transaction
from app.jobs import registry, runner, tasks
from app.jobs import service as jobs
from app.jobs.errors import HoldLost, TryLater
from app.jobs.models import Job
from app.jobs.registry import Lane
from app.organizations import repository as orgs_repo


async def _clear_jobs(kind: str) -> None:
    async with transaction() as session:
        await session.execute(delete(Job).where(Job.kind == kind))


async def _get_job(job_id: UUID) -> Job:
    async with transaction() as session:
        result = await session.execute(select(Job).where(Job.id == job_id))
        return result.scalar_one()


async def _wait_for_count(kind: str, state: str, expected: int, seconds: float = 15.0) -> None:
    async with asyncio.timeout(seconds):
        while True:
            async with transaction() as session:
                result = await session.execute(
                    select(func.count())
                    .select_from(Job)
                    .where(Job.kind == kind, Job.state == state)
                )
                if result.scalar_one() >= expected:
                    return
            await asyncio.sleep(0.05)


async def test_two_workers_run_each_of_200_jobs_once() -> None:
    kind = f"test.many.{uuid4().hex[:8]}"
    seen: list[str] = []

    @registry.handles(kind, lane=Lane.NOW)
    async def handle(job: Job) -> None:
        seen.append(str(job.payload["n"]))

    async with transaction() as session:
        for i in range(200):
            await jobs.add(session, kind, payload={"n": i})

    stop = asyncio.Event()
    workers = [asyncio.create_task(runner.run(stop)) for _ in range(2)]
    try:
        await _wait_for_count(kind, "done", 200, seconds=20.0)
    finally:
        stop.set()
        await asyncio.gather(*workers)

    assert len(seen) == 200
    assert set(seen) == {str(i) for i in range(200)}
    await _clear_jobs(kind)


async def test_a_rolled_back_transaction_leaves_no_job() -> None:
    kind = f"test.rollback.{uuid4().hex[:8]}"

    @registry.handles(kind, lane=Lane.MAIL)
    async def handle(job: Job) -> None:
        return None

    with contextlib.suppress(RuntimeError):
        async with transaction() as session:
            await jobs.add(session, kind, payload={"x": 1})
            raise RuntimeError("boom")

    async with transaction() as session:
        result = await session.execute(
            select(func.count()).select_from(Job).where(Job.kind == kind)
        )
        assert result.scalar_one() == 0


async def test_expired_hold_is_reclaimed_and_completed_by_another_worker() -> None:
    kind = f"test.reclaim.{uuid4().hex[:8]}"
    runs = 0

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        nonlocal runs
        runs += 1

    async with transaction() as session:
        job = await jobs.add(session, kind)
        assert job is not None
        job_id = job.id

    async with transaction() as session:
        taken = await jobs.take(session, Lane.WRITE, busy_orgs=[])
        assert taken is not None
        assert taken.id == job_id
        await session.execute(
            update(Job).where(Job.id == job_id).values(held_until=func.now() - timedelta(seconds=5))
        )

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        await _wait_for_count(kind, "done", 1, seconds=10.0)
    finally:
        stop.set()
        await worker

    finished = await _get_job(job_id)
    assert finished.state == "done"
    assert finished.attempts == 2
    assert runs == 1
    await _clear_jobs(kind)


async def test_a_slow_worker_that_lost_its_hold_saves_nothing() -> None:
    kind = f"test.lost_hold.{uuid4().hex[:8]}"

    @registry.handles(kind, lane=Lane.WRITE)
    async def handle(job: Job) -> None:
        return None

    async with transaction() as session:
        job = await jobs.add(session, kind, payload={"step": 0})
        assert job is not None
        job_id = job.id

    async with transaction() as session:
        first = await jobs.take(session, Lane.WRITE, busy_orgs=[])
        assert first is not None
        stale_token = first.held_by
        assert stale_token is not None
        await session.execute(
            update(Job).where(Job.id == job_id).values(held_until=func.now() - timedelta(seconds=5))
        )

    async with transaction() as session:
        assert await jobs.reclaim_expired(session) >= 1
        second = await jobs.take(session, Lane.WRITE, busy_orgs=[])
        assert second is not None
        assert second.held_by is not None
        assert second.held_by != stale_token
        fresh_token = second.held_by

    async def stale_commit() -> None:
        async with transaction() as session:
            await session.execute(update(Job).where(Job.id == job_id).values(payload={"step": 99}))
            await jobs.require_finish(session, job_id, stale_token)

    with pytest.raises(HoldLost):
        await stale_commit()

    after_stale = await _get_job(job_id)
    assert after_stale.payload == {"step": 0}
    assert after_stale.state == "running"
    assert after_stale.held_by == fresh_token

    async with transaction() as session:
        assert await jobs.finish(session, job_id, fresh_token) is True
    await _clear_jobs(kind)


async def test_lock_key_jobs_never_overlap_and_run_in_order() -> None:
    kind = f"test.lock.{uuid4().hex[:8]}"
    lock_key = f"person:{uuid4().hex[:8]}"
    active = 0
    max_active = 0
    order: list[int] = []

    @registry.handles(kind, lane=Lane.NOW)
    async def handle(job: Job) -> None:
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        order.append(int(job.payload["seq"]))
        await asyncio.sleep(0.05)
        active -= 1

    base = datetime.now(UTC) - timedelta(seconds=10)
    async with transaction() as session:
        for seq in range(5):
            await jobs.add(
                session,
                kind,
                payload={"seq": seq},
                run_at=base + timedelta(milliseconds=seq * 100),
                lock_key=lock_key,
            )

    stop = asyncio.Event()
    workers = [asyncio.create_task(runner.run(stop)) for _ in range(3)]
    try:
        await _wait_for_count(kind, "done", 5, seconds=15.0)
    finally:
        stop.set()
        await asyncio.gather(*workers)

    assert max_active == 1
    assert order == [0, 1, 2, 3, 4]
    await _clear_jobs(kind)


async def test_once_key_creates_one_job_and_repeats_frees_it() -> None:
    kind = f"test.once.{uuid4().hex[:8]}"
    once_key = f"once:{uuid4().hex[:8]}"
    repeat_kind = f"test.repeat.{uuid4().hex[:8]}"
    repeat_key = f"rep:{uuid4().hex[:8]}"

    @registry.handles(kind, lane=Lane.PLAN)
    async def handle(job: Job) -> None:
        return None

    @registry.handles(repeat_kind, lane=Lane.PLAN, repeats=True)
    async def handle_repeat(job: Job) -> None:
        return None

    async with transaction() as session:
        first = await jobs.add(session, kind, once_key=once_key)
        second = await jobs.add(session, kind, once_key=once_key)

    assert first is not None
    assert second is None
    assert tasks.clean_old_jobs is not None

    later = datetime.now(UTC) + timedelta(minutes=10)
    async with transaction() as session:
        await session.execute(delete(Job).where(Job.lane == Lane.PLAN.value))
        pushed = await jobs.push_back(session, repeat_kind, once_key=repeat_key, run_at=later)
        assert pushed is not None
        pushed_again = await jobs.push_back(
            session,
            repeat_kind,
            once_key=repeat_key,
            run_at=datetime.now(UTC) - timedelta(seconds=1),
        )
        assert pushed_again is not None
        assert pushed_again.id == pushed.id

    async with transaction() as session:
        taken = await jobs.take(session, Lane.PLAN, busy_orgs=[])
        assert taken is not None
        assert taken.id == pushed.id
        assert taken.once_key is None
        next_job = await jobs.add(session, repeat_kind, once_key=repeat_key)
        assert next_job is not None
        assert next_job.id != taken.id

    await _clear_jobs(kind)
    await _clear_jobs(repeat_kind)


async def test_try_later_keeps_attempts_and_plain_error_stops_after_five(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(runner, "BACKOFF_SECONDS", (0.01,))
    monkeypatch.setattr(runner, "POLL_SECONDS", 0.05)

    defer_kind = f"test.defer.{uuid4().hex[:8]}"
    fail_kind = f"test.fail.{uuid4().hex[:8]}"
    defer_calls = 0
    fail_calls = 0

    @registry.handles(defer_kind, lane=Lane.MAIL)
    async def handle_defer(job: Job) -> None:
        nonlocal defer_calls
        defer_calls += 1
        if defer_calls <= 6:
            raise TryLater(after=timedelta(milliseconds=10))

    @registry.handles(fail_kind, lane=Lane.MAIL)
    async def handle_fail(job: Job) -> None:
        nonlocal fail_calls
        fail_calls += 1
        raise ValueError("broken")

    async with transaction() as session:
        defer_job = await jobs.add(session, defer_kind)
        fail_job = await jobs.add(session, fail_kind)
        assert defer_job is not None
        assert fail_job is not None

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        await _wait_for_count(defer_kind, "done", 1, seconds=15.0)
        await _wait_for_count(fail_kind, "stopped", 1, seconds=15.0)
    finally:
        stop.set()
        await worker

    done_defer = await _get_job(defer_job.id)
    assert done_defer.attempts == 1
    assert defer_calls == 7

    stopped_fail = await _get_job(fail_job.id)
    assert stopped_fail.attempts == 5
    assert fail_calls == 5
    assert stopped_fail.error is not None
    assert "broken" in stopped_fail.error
    await _clear_jobs(defer_kind)
    await _clear_jobs(fail_kind)


async def test_one_organization_with_100_jobs_does_not_block_another() -> None:
    kind = f"test.fair.{uuid4().hex[:8]}"
    async with transaction() as session:
        org_a = (await orgs_repo.create_organization(session, name="Org A", time_zone="UTC")).id
        org_b = (await orgs_repo.create_organization(session, name="Org B", time_zone="UTC")).id
    gate = asyncio.Event()
    org_b_started = asyncio.Event()
    org_a_started = 0

    @registry.handles(kind, lane=Lane.PLAN)
    async def handle(job: Job) -> None:
        nonlocal org_a_started
        if job.organization_id == org_a:
            org_a_started += 1
            await gate.wait()
        else:
            org_b_started.set()

    base = datetime.now(UTC) - timedelta(seconds=10)
    async with transaction() as session:
        for i in range(100):
            await jobs.add(
                session,
                kind,
                organization_id=org_a,
                run_at=base + timedelta(milliseconds=i),
            )
        await jobs.add(
            session,
            kind,
            organization_id=org_b,
            run_at=base + timedelta(seconds=5),
        )

    stop = asyncio.Event()
    worker = asyncio.create_task(runner.run(stop))
    try:
        await asyncio.wait_for(org_b_started.wait(), timeout=5.0)
        assert org_a_started <= 2
    finally:
        gate.set()
        stop.set()
        await worker

    await _clear_jobs(kind)
