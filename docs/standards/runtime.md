---
description: 'Rules for settings, logs, waiting, scaling and dependencies in Melos.'
---

# Runtime

## Settings

- `app/config.py` and `frontend/shared/config/env.ts` are the only files that read the environment.
- A setting exists because servers differ: an address, a key, a password. Anything with one good answer is a constant, next to the code that uses it.
- A missing or wrong setting stops the process at the start, and says which one.
- A new one needs a row in [Settings](/reference/settings), a line in `.env.example`, both compose files, and a maintainer's yes.

## Several copies

Everything must work with two copies of each container running.

| Don't                                                      | Do                                                 |
| ---------------------------------------------------------- | -------------------------------------------------- |
| Keep anything in a module variable between requests        | PostgreSQL                                         |
| Start work with `asyncio.create_task` or `BackgroundTasks` | A [job](/architecture/jobs). It survives a restart |
| Run something on a timer in the API                        | A job by the clock                                 |
| Write a file next to the code                              | `clients/storage/`                                 |

What is made once and only read, such as the database engine or an HTTP client, may live in a module.

## Never block

One slow call that isn't async stops everyone on that process.

- Use async libraries for anything that waits.
- A library that isn't async, or real work such as resizing an image or making an embedding, goes through `asyncio.to_thread`.
- Every call to the outside has a timeout.

## Starting and stopping

- `lifespan` in `main.py` opens and closes what the API needs, in that order.
- Migrations run once, before anything starts, in the `migrate` container. The API never runs them itself.
- On `SIGTERM` the API stops taking requests and the worker stops taking jobs. Nothing half done is saved.
- `/ready` answers 200 only if the database does. It checks nothing outside, or one provider's bad day would restart our servers.

## Logs

- One line for one event, to standard output, with `logging.getLogger(__name__)`. No `print`.
- Always log the request id or the job id, so a person's error message can be found.
- **Never log** the text of an update, post, chat, note or prompt, an email address, a key, a token or a link with one inside. Log ids.
- `error` means someone should look. `warning` means it was handled. A person's typing mistake is neither.

## Errors in Sentry

Off unless whoever runs the server sets a DSN. Then every `logger.error` and every crash is reported, so the level you log with decides who gets woken up.

- `clients/sentry.py` and `frontend/shared/lib/sentry.ts` decide what is sent: the type, the stack, the version, and the request or job id. Everything the SDK can collect about a person is off.
- **The message of an error is always removed.** Databases, parsers and AI providers quote the text they choked on.
- An error the backend has answered isn't reported again by the website. Neither is someone closing a page before it has loaded. A provider that is busy is a `warning`.
- An error boundary calls `useReportError`. It keeps errors that come before Sentry has started.
- Browsers report to `app/api/errors`, which passes on the report and none of the visitor's headers.
- A new version of the Next.js SDK that collects something new doesn't compile until someone decides about it. For Python, read its changelog.

## Dependencies

- A new one needs to be agreed in an issue. Twenty lines of our own often beat a package.
- Pin exact versions, and take the newest one that is at least a week old.
- Check that it is alive, that its licence fits AGPL-3.0, and that it runs on both `amd64` and `arm64`.
- Commit the lock file with it.
