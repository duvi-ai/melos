# backend/AGENTS.md

Python 3.13, FastAPI, async SQLAlchemy 2, Alembic, uv. The rules in the root `AGENTS.md` apply here too. The long version is `docs/standards/structure.md`.

## One folder per domain

Copy `app/health/`. Add only the files a domain needs.

| File              | Does                                               | Never                                      |
| ----------------- | -------------------------------------------------- | ------------------------------------------ |
| `router.py`       | Path, dependencies, schema, one service call       | Holds logic, imports a model or repository |
| `schemas.py`      | What comes in (`Body`) and goes out (`Out`)        |                                            |
| `service.py`      | The rules of the product                           | Sees a `Request`, writes a query           |
| `repository.py`   | Every query of this domain                         | Decides anything, serves another domain    |
| `models.py`       | SQLAlchemy models                                  |                                            |
| `dependencies.py` | FastAPI dependencies, such as the signed-in person |                                            |
| `tasks.py`        | Job handlers. Each calls a service                 | Holds logic                                |

`scripts/check_structure.py` refuses anything else. If it refuses something you think is right, ask. Do not edit the script to get past it.

## Rules

- **The website, MCP and the agent call the same service.** If a rule lives in a router or a tool, it is in the wrong place.
- **A domain calls another domain's service,** never its repository. A repository may join another domain's table to read, and never writes to it.
- **Every query in an organization's data takes `organization_id`** and filters on it. A wrong id is a 404, never a 403, so nobody learns that it exists.
- **Never call `commit()` or `rollback()`.** Routes take `Session` from `app.database`, which commits before the response is sent. Everything else opens `async with transaction() as session`.
- **Never hold a transaction open** while waiting for a model, an email server or a web page. Read, close, call, open, save.
- **Slow work is a job,** saved in the same transaction as the change that caused it. A job must be safe to run twice.
- **Only `config.py` reads the environment. Only `clients/` talks to the outside.**
- **Migrations go forward only.** Never edit one that has been merged.
- **Raise `AppError(code, message, status)`.** Never return an error, and never swallow one.

## Commands, from `backend/`

| Task             | Command                                                     |
| ---------------- | ----------------------------------------------------------- |
| Install          | `uv sync`                                                   |
| Lint and fix     | `uv run ruff check --fix .`                                 |
| Types            | `uv run pyright`                                            |
| Structure        | `uv run python scripts/check_structure.py`                  |
| Tests            | `uv run pytest -q`                                          |
| New migration    | `uv run alembic revision --autogenerate -m "posts"`         |
| Run migrations   | `uv run alembic upgrade head`                               |
| Add a dependency | `uv add "name==1.2.3"`, after the task or an issue names it |

Read every generated migration before keeping it. Name it by number, like the ones already there.
