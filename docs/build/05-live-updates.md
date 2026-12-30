# 05 Live Updates

**Goal:** a change made by one person shows up on another's open page by itself.

## Read first

- [Live Updates](/architecture/live-updates), all of it
- FastAPI on [server-sent events](https://fastapi.tiangolo.com/tutorial/server-sent-events/)
- [redis-py, asyncio](https://redis.readthedocs.io/en/stable/examples/asyncio_examples.html)
- `frontend/shared/api/events.ts`

## Build

1. **Redis** in both compose files, pinned, with no password on the private network and nothing kept on disk. `REDIS_URL`.
2. **`events/service.py`:** `tell_organization(session, organization_id, kind, id)` and `tell_person(...)`. They remember the signal on the session and send it after the commit.
3. **`GET O/events`** in `events/router.py`: one Redis subscription to the organization's channel and the person's own.
4. **One connection in the app shell,** and `useSignal(kind, handle)` for pages.
5. **The first use:** People refreshes when a member joins, changes or leaves. Signal kind `member`. Add it to the table in Live Updates.

## Traps

- **After the commit** means after the transaction has closed. `after_commit(session, call)` in `database.py` keeps the call with the session, and `transaction()` runs it at the end. A rollback throws it away. SQLAlchemy's own `after_commit` event can't do this, because its handler isn't async.
- **If Redis is down, saving must still work.** Log a warning and go on. This is the one failure we let pass, because a signal may always be lost.
- **The connection must not hold a database connection for hours.** With `yield` in the route itself, a dependency with `scope="function"` may stay open until the stream ends. Check the member in a normal transaction that closes first, and prove it with the count below.
- **FastAPI's `EventSourceResponse` already sends a ping every 15 seconds** and turns off buffering in nginx. Don't write your own.
- **People lose access while connected.** Check the membership again every minute, and close the stream if it is gone.
- **A browser opens at most six connections** to one site over HTTP/1.1, and every tab uses one. HTTP/2 at the proxy solves it. Say so in [Self-hosting](/getting-started/self-hosting).
- **`EventSource` reconnects by itself,** except after some errors, when it closes for good. `openEvents` tells you through `onClosed`. Then wait, a little longer each time, and open a new one. `onOpen` runs each time it connects again: load again there.

## Done when

- [ ] Two browsers, two people: a role changed in one shows in the other within a second.
- [ ] 50 open streams, and `SELECT count(*) FROM pg_stat_activity` doesn't grow with them. Show both numbers.
- [ ] With Redis stopped, changing a role still works. After it is back, live updates return without a reload.
- [ ] Someone from another organization gets a 404 on the stream. The test from task 03 covers it.
- [ ] Two backend containers: a change through one reaches a browser on the other.
- [ ] `docker compose stop backend` takes less than ten seconds with streams open.
