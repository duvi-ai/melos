# 01 The Job Queue

**Goal:** slow work is saved as a row, and a worker does it, exactly once, whatever crashes.

Everything slow later stands on this, so it comes first and gets the most careful tests.

## Read first

- [Jobs](/architecture/jobs), all of it. It is the specification.
- [Data](/standards/data#transactions), [Runtime](/standards/runtime), [Testing](/standards/testing)
- PostgreSQL on [SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html) and [NOTIFY](https://www.postgresql.org/docs/current/sql-notify.html)

## Build

1. **Migration `0002_jobs`:** the `jobs` table from the [data model](/architecture/data-model#running). `UNIQUE (once_key)`. An index on `(lane, run_at)` where `state = 'waiting'`, one on `held_until` where `state = 'running'`, one on `lock_key` where `state = 'running'`. `organization_id` has no foreign key yet. Task 03 adds it.
2. **`jobs/models.py`, `jobs/repository.py`:** add, take, renew, finish, put back, stop, delete old ones.
3. **`jobs/service.py`:** `add(session, kind, *, organization_id, user_id, payload, run_at, lock_key, once_key)`. It takes the caller's session, so the job is saved with the change that caused it, and sends the `NOTIFY` in the same transaction. The lane comes from the kind, not from the caller. Beside it `push_back(...)`: the same, but if a job with that `once_key` is still waiting, its `run_at` moves. A kind registered with `repeats=True` gives its `once_key` free when a worker takes it.
4. **`jobs/registry.py`:** a decorator that says which function handles a kind, and in which lane:

   ```python
   @handles("mail.sign_in", lane=Lane.MAIL)
   async def send_sign_in_link(job: Job) -> None: ...
   ```

5. **`jobs/errors.py`:** `TryLater(after: timedelta | None)`, which doesn't count as a try, `Outside`, for a network failure, and `Blocked(reason)`, for a wrong key. `clients/` raises these later.
6. **`jobs/runner.py`:** takes jobs for each lane, runs them, renews the hold, saves the result.
7. **`app/worker.py`:** imports every `tasks.py`, starts the lanes, listens for `NOTIFY`, looks once a second, stops on `SIGTERM`.
8. **One real clock job,** `jobs.clean`, once a day: deletes done jobs older than 30 days. It proves the clock and `once_key`.
9. **`app/cli.py`** with `jobs`: waiting, running and stopped jobs, with their error.
10. **A `worker` service** in both compose files: the backend's image, `python -m app.worker`, `stop_grace_period: 70s`.

## Not in this task

Any handler but `jobs.clean`. A page to look at jobs. Priorities inside a lane.

## Traps

- **`SKIP LOCKED` doesn't enforce `lock_key`.** Two workers can take two different rows with the same key at the same moment. Make a second running one impossible with a unique partial index on `lock_key` where `state = 'running'`, and treat a conflict as "look again". When looking for a job, already leave out those whose key is taken, or you find the same row forever:

  ```sql
  UPDATE jobs SET state = 'running', held_by = :token, held_until = now() + interval '2 minutes', attempts = attempts + 1
  WHERE id = (
    SELECT id FROM jobs j
    WHERE lane = :lane AND state = 'waiting' AND run_at <= now()
      AND (lock_key IS NULL OR NOT EXISTS (
        SELECT 1 FROM jobs o
        WHERE o.lock_key = j.lock_key
          AND (o.state = 'running'
            OR (o.state = 'waiting' AND o.run_at <= now() AND (o.run_at, o.id) < (j.run_at, j.id)))
      ))
    ORDER BY run_at, id
    FOR UPDATE SKIP LOCKED LIMIT 1
  )
  RETURNING *
  ```

  We tried it with 12 workers and 400 jobs. An organization that already uses half of this worker's lane is left out in the same place.

- **Oldest first among the same `lock_key`,** or a person's second message is answered before the first.
- **The hold needs a token, not a worker's name.** Give each take a new random `held_by`. Finishing and renewing say `WHERE id = :id AND held_by = :token`. No row changed means the hold is lost, and the result is thrown away in the same transaction.
- **Renewing runs beside the work.** If the handler blocks the event loop, the hold runs out. [Runtime](/standards/runtime#never-block)
- **`LISTEN` needs its own asyncpg connection,** outside SQLAlchemy's pool, and a new `LISTEN` after it drops.
- **`NOTIFY` in a transaction arrives after the commit.** That is what we want. Don't send it by hand afterwards.
- **`except Exception` doesn't catch `CancelledError`.** On stopping, hand the job back in a `finally`, without counting a try.
- **Use the database's `now()`,** not Python's. Two machines never agree on the time.

## Done when

`tests/test_jobs.py` proves, against the real database:

- [ ] Two workers and 200 jobs: each job is done once.
- [ ] A change that rolls back leaves no job.
- [ ] A worker that dies mid-job: another one does it after the hold runs out.
- [ ] A slow worker that lost its hold saves nothing.
- [ ] Two jobs with one `lock_key` never run together, and run in order.
- [ ] Adding the same `once_key` twice gives one job.
- [ ] `TryLater` doesn't use up a try. A plain error stops after five.
- [ ] One organization with 100 jobs doesn't hold up another with one.

And by hand:

- [ ] `docker compose up --wait` starts the worker, and `docker compose stop worker` ends it cleanly. Show the log.
- [ ] `docker compose exec backend python -m app.cli jobs` lists `jobs.clean`.
- [ ] `docker compose up --scale worker=2` still adds only one `jobs.clean` a day.
