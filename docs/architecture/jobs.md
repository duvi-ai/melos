---
description: 'The Melos job queue in PostgreSQL: holds, retries, schedules and what to watch for.'
---

# Jobs

Everything slow is a job: one row in the `jobs` table. A worker takes a row, does it and marks it done. PostgreSQL is the queue, so there is no second service to run, and a job is saved in the same transaction as the change that caused it. A chat message can't exist without its reply being queued.

## Taking a job

```mermaid
stateDiagram-v2
    [*] --> waiting: saved with the change
    waiting --> running: a worker holds it for 2 minutes
    running --> running: renewed every 30 seconds
    running --> done: result saved
    running --> waiting: failed, try again later
    running --> waiting: the worker died, the hold ran out
    running --> stopped: gave up
```

1. In one short transaction, a worker picks the oldest due job of a lane with `FOR UPDATE SKIP LOCKED`, sets `held_by` and `held_until`, adds one to `attempts`, and commits. PostgreSQL's docs name [queue-like tables](https://www.postgresql.org/docs/current/sql-select.html) as the use for it.
2. It works with no transaction open, and renews the hold every 30 seconds.
3. It saves the result and marks the job done in one transaction, only if it still holds the job. A slow worker that comes back after another took over saves nothing.

New jobs send a `NOTIFY`, which [arrives only once the transaction commits](https://www.postgresql.org/docs/current/sql-notify.html). Workers also look once a second, so a missed signal costs a second.

## Lanes

Each lane has its own share of the worker, so a busy lane never blocks another.

| Lane    | Jobs                                                        | At once |
| ------- | ----------------------------------------------------------- | ------- |
| `now`   | Chat replies, edits. Someone is watching                    | 8       |
| `mail`  | Sign-in links, invites                                      | 4       |
| `write` | Draft runs, embeddings                                      | 4       |
| `plan`  | Wakes, morning checks, weekly plans, summaries, cleaning up | 4       |

Inside a lane, the oldest due job goes first, and in each worker one organization uses at most half of it.

## Two keys

| Key        | Says                                                                  | Effect                                                        |
| ---------- | --------------------------------------------------------------------- | ------------------------------------------------------------- |
| `lock_key` | What the job touches: `person:<organization>:<user>` or `post:<post>` | Only one job with this key runs at a time. The next one waits |
| `once_key` | What the job is: `weekly:<organization>:<user>:2027-01-04`            | Unique. A second one is not added                             |

Every reply of a person's agent uses the same `person:` key, and every wake the same `wake:` key, so two wakes can't both think they are the first message today, and a wake that takes a minute never holds up the chat. A draft run uses `post:` for the same reason.

A job that waits for another try doesn't block newer ones with its key. Only jobs that are due count.

## Jobs by the clock

There is no separate scheduler. Once a minute, each worker adds the morning checks and weekly plans that are due in each person's time zone. Such a job is registered with `find_due`, which says for whom it is time. A job marked `daily=True`, such as cleaning up, is added once a day. The `once_key` holds the day and lets only one through, also when the clocks change. A run missed by up to 12 hours is added late, and an older one is skipped.

## When a job fails

`clients/` turns every outside failure into one of these. The queue knows nothing about providers.

| What went wrong                                    | What the queue does                                                                                                                                                      |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Called too often                                   | Waits as long as the provider asks, or a minute. Doesn't count as a try. In `now` it counts, because someone is watching                                                 |
| Overloaded, or the network failed                  | Tries again after 30 seconds, then 2, 10 and 30 minutes, each a little random. In `now`: once more after 2 seconds, then it stops                                        |
| The key is wrong, or the spending limit is reached | A job in `now` stops at once, because someone is watching: "Unable to reply. Try again." Others wait and are looked at again every 5 minutes. Admins see why in Settings |
| The answer doesn't fit                             | One more request that says what was wrong. Then it raises `Final`, which stops the job at once                                                                           |
| A bug in our code                                  | Stops after five tries, two in `now`, and keeps the error                                                                                                                |

LangChain's own retries are off. Only the queue retries, or a job would be tried many times over.

**A job that stops can say so.** `@handles(..., on_stop=...)` runs in the transaction that stops it, also when its last worker died, so the open page hears of it. "Try again" starts the same job over with `jobs.restart`.

**A job that waits for its next try can say so too.** `@handles(..., on_wait=...)` runs in the transaction that puts it back, so the page can say when Melos tries again. "Try now" is `jobs.start_now`, which moves that time to now and leaves a running job alone.

**A long job can say how far it is.** `jobs.add_to_payload` adds to the payload of the job a worker holds, such as the ids of the people a launch is shared out among. A worker that lost its hold can't.

A stopped job is shown where it belongs: "Unable to reply. Try again." beside the message, never a spinner that doesn't end. `python -m app.cli jobs` lists waiting and stopped ones.

## Rules for writing one

- **Payloads hold ids only.** The job reads fresh data, so one that waited an hour doesn't work from old text.
- **Running twice must do no harm.** Save one result, once, at the end.
- **Handlers live in the domain's `tasks.py`** and call a service. `jobs/` only runs the queue.
- **Email is the exception.** If a worker dies between sending and saving, someone gets the same email twice. For a sign-in link that is better than none.

Done jobs are deleted after 30 days. Stopped ones stay until someone deals with them.

## Restarts

On `SIGTERM` a worker takes no more jobs, gets a minute to finish the ones it has, and hands back the rest.

When the database is away, a worker keeps looking and goes on once it is back.

Each time a worker has looked for expired holds, about once a second, it touches `/tmp/worker-alive`. The compose files call it unhealthy when that file is over a minute old, so a worker that hangs or can't reach the database shows up in `docker compose ps`. Docker doesn't restart an unhealthy container by itself. Its jobs are safe: the holds run out and another worker takes them.

## Things that bite

- **`SKIP LOCKED` doesn't enforce `lock_key`.** Two workers can take two different rows with the same key at the same moment. A unique partial index on `lock_key` where `state = 'running'` makes a second one impossible, and a conflict means "look again".
- **Oldest first among the same `lock_key`,** or a person's second message is answered before the first.
- **The hold needs a token, not a worker's name.** Give each take a new random `held_by`. Finishing and renewing say `WHERE id = :id AND held_by = :token`. No row changed means the hold is lost, and the result is thrown away in the same transaction.
- **Renewing runs beside the work.** If the handler blocks the event loop, the hold runs out. [Runtime](/standards/runtime#never-block)
- **`LISTEN` needs its own asyncpg connection,** outside SQLAlchemy's pool, and a new `LISTEN` after it drops.
- **`NOTIFY` in a transaction arrives after the commit.** That is what we want. Don't send it by hand afterwards.
- **`except Exception` doesn't catch `CancelledError`.** On stopping, hand the job back in a `finally`, without counting a try.
- **Use the database's `now()`,** not Python's. Two machines never agree on the time.
- **Clocks change.** 08:00 can be missing or come twice when summer time starts and ends. Work out the next time with `zoneinfo`, and put the day in the `once_key`, not the hour.
- **Pushing a job back changes one row.** `push_back` with a `once_key` and `repeats=True` frees the key once the job runs. It never moves past `longest` after the first time, or a busy day would never get its turn.
