---
description: 'Where code goes in the Melos repo, and which part may call which.'
---

# Structure

Where code goes. `backend/scripts/check_structure.py` and ESLint refuse the wrong place. [Decisions](/architecture/decisions#fastapi-grouped-by-domain) has the projects this shape was compared with.

## The repo

```text
melos/
├── backend/            the API, MCP and the worker
├── frontend/           the website
├── docs/               these pages
├── infrastructure/
│   ├── compose/        Docker Compose for your laptop
│   ├── docker/         one Dockerfile per image
│   └── proxy/          one address for the website and coding agents
├── scripts/            checks that cover the whole repo
├── .github/            checks, releases, issue forms
└── docker-compose.yml  what people who host it run
```

## The backend

```text
backend/
├── app/
│   ├── main.py         starts the API: middleware, error handlers, routers
│   ├── worker.py       starts the worker
│   ├── cli.py          commands for whoever runs the server
│   ├── config.py       every setting. Nothing else reads the environment
│   ├── database.py     engine, Base, Timestamped, Session, transaction
│   ├── errors.py       AppError and the error shape
│   ├── schemas.py      Body, Out, Data
│   ├── paging.py       the page of a list and its cursor
│   ├── request_id.py   gives each request an id
│   │
│   ├── auth/ users/ organizations/ profiles/
│   ├── features/ updates/ posts/ launches/ comments/ bell/
│   ├── chat/ notes/ search/ events/ health/
│   │
│   ├── agent/          loop, runs, page, words, tools, prompts, skills
│   ├── mcp/            the server and its three tools
│   ├── oauth/          sign-in for coding agents
│   ├── jobs/           the queue
│   └── clients/        everything outside: model, embeddings, mail, web, Redis, Sentry
├── alembic/versions/   0001_extensions.py, 0002_...
├── scripts/
└── tests/
```

Two kinds of folder. A **domain** is something people know by name, such as a post. A **part** is machinery, such as the queue.

### Inside a domain

A domain has these files and no others. Start with the ones you need.

| File              | Does                                         | Never                                              |
| ----------------- | -------------------------------------------- | -------------------------------------------------- |
| `router.py`       | Path, dependencies, schema, one service call | Holds a rule, a query or an `if` about the product |
| `schemas.py`      | What comes in and goes out                   |                                                    |
| `service.py`      | The rules of the product                     | Sees a `Request`, writes a query                   |
| `repository.py`   | Every query of this domain                   | Decides anything                                   |
| `models.py`       | SQLAlchemy models                            |                                                    |
| `dependencies.py` | FastAPI dependencies                         |                                                    |
| `tasks.py`        | Job handlers, each calling a service         | Holds a rule                                       |

**A domain with three or more services has folders** instead, `service/` and `repository/`, with one file for each topic. The main one has the name of the domain, and `__init__.py` stays empty:

```text
posts/
├── router.py  schemas.py  models.py
├── service/       posts, drafts, versions, planning, launches, search
└── repository/    posts, versions, planning
```

With one or two, it stays flat: `service.py` and `service_parts.py`. The checker refuses a mix of both.

No `utils.py`, `helpers.py` or `common.py`. A function belongs to the domain whose words it uses.

### A client

A client is the only place that knows one outside service: its package, its address and its errors.

- **One way to do it is one file:** `clients/web.py`, `clients/redis.py`. `clients/mail/` is a folder because the look of an email is a second file.
- **Two or more is a folder,** with one file for each provider:

```text
clients/embeddings/
├── __init__.py    what the rest of Melos calls. It picks the provider from the settings
├── local.py       FastEmbed, on our own server
├── openai.py      OpenAI, and every server that speaks like it
└── vectors.py     our own type, and its arithmetic
```

- Nothing outside the folder asks which provider is in use.
- A provider's file turns its errors into those of `jobs/errors.py`.
- **A new provider needs a person who will use it** and a real key to try it with. First see whether an address setting is enough, because many services speak like OpenAI.

### Which folder owns which table

Only its owner writes to a table.

| Folder                                         | Tables                                                                          |
| ---------------------------------------------- | ------------------------------------------------------------------------------- |
| `auth/`                                        | `login_links`, `sessions`                                                       |
| `users/`                                       | `users`                                                                         |
| `organizations/`                               | `organizations`, `memberships`, `teams`, `invites`                              |
| `profiles/`                                    | `voice_samples`. For the profile in `memberships` it calls `organizations/`     |
| `features/`, `updates/`, `notes/`, `comments/` | The table of the same name                                                      |
| `posts/`                                       | `posts`, `post_versions`, `post_events`, `post_updates`                         |
| `launches/`                                    | `launches`                                                                      |
| `chat/`                                        | `messages`, `agent_actions`                                                     |
| `search/`                                      | `embedding_model`                                                               |
| `oauth/`                                       | `connections`, `oauth_clients`, `oauth_requests`, `oauth_codes`, `oauth_tokens` |
| `agent/`                                       | `model_calls`                                                                   |
| `jobs/`                                        | `jobs`                                                                          |

`oauth/`, `agent/` and `jobs/` keep their tables the same way as a domain: `models.py`, `repository.py`, `service.py`.

### One request

```mermaid
sequenceDiagram
    participant R as router.py
    participant S as service.py
    participant Q as repository.py
    participant D as PostgreSQL
    Note over R: Session opens a transaction
    R->>S: publish(session, member, body)
    S->>Q: get(session, organization_id, post_id)
    Q->>D: SELECT
    S->>S: checks the rules
    S->>Q: add_event(session, ...)
    S-->>R: the post
    Note over R: commit, then the answer is sent
```

- The router turns the model into its schema: `Data(data=PostOut.model_validate(post))`.
- Every function takes `session` first. In the data of an organization, `organization_id` comes next.
- Functions, not classes. A service is a module: `from app.notes import service as notes`, or `from app.posts.service import posts, versions`.

### Who may call whom

| From                                                    | May call                                                                 |
| ------------------------------------------------------- | ------------------------------------------------------------------------ |
| `router.py`, `tasks.py`, `mcp/tools.py`, `agent/tools/` | A service                                                                |
| `service.py`                                            | Its own repository, any service, `clients/`, `jobs/service.py`           |
| `repository.py`                                         | The database. It may join another domain's table to read, never to write |
| `clients/`                                              | The outside. It knows nothing about posts or people                      |

A domain never imports `agent/` or `mcp/`. Only `health/` may ask `agent/` how it is doing. When a new chat message needs a reply, `chat/service/chat.py` adds a job named `agent.reply`, and `agent/tasks.py` handles it.

Two services must never import each other, and a function import doesn't hide the circle. These are settled:

- `organizations/` calls `auth/`, `users/`, `posts/` and `jobs/`. None of them calls it back.
- `posts/` calls neither `organizations/` nor `updates/`, because both lead back to it. What it needs from their tables, its repository reads.
- `comments/` calls `posts/`, which knows nothing about comments.
- `launches/` calls `posts/`, `chat/` and `organizations/`. A part is a post, so `posts/` keeps the rules for it in `service/launches.py` and knows a launch only by its id.
- `bell/` has no table. Its repository reads comments and posts, and `organizations/` saves when it was opened. Nothing calls it.
- `search/` calls `updates/` and `posts/`. Neither calls it back: they add a job, and `search/tasks.py` handles it.
- `profiles/` calls `organizations/`. What is private goes with the membership in the database, so leaving needs no call to `profiles/`, `notes/` or `chat/`.
- Models may be imported for their types anywhere but in `router.py`, `schemas.py` and `mcp/`.

A repository function that really works across organizations, such as a cleaning job, ends in `_everywhere`. The checker then lets it through, and a reviewer sees it.

### The agent

```text
agent/
├── service.py          calls a model and records it
├── loop.py             call the model, run its tools, repeat
├── tasks.py            the jobs that start all of it
├── runs/               one file for each kind of run
│   ├── reply.py        answers in the chat
│   ├── drafts.py       writes a post
│   ├── mentions.py     answers an @melos in a comment
│   ├── wakes.py        when nobody asked: planning, moving, the morning
│   ├── launching.py    shares out a launch
│   └── summary.py      folds the older chat
├── page/               what it sees: context.py, views.py, texts.py
├── words/              checks.py, edits.py, and readers.py, the fresh reader
├── tools/              one file per tool, in the groups below
│   └── reading/ posts/ launches/ person/ organization/ endings/
├── prompts/*.md        the rules, and one file for each kind of call
└── skills/*.md         planning, writing, editing, launches
```

## The frontend

```text
frontend/
├── app/                routes and layouts only
├── views/<page>/       one folder per page
├── widgets/            app-shell, auth-shell, error-reports
├── features/<action>/  one thing a person does
├── entities/<thing>/   post, update, person
└── shared/             ui, lib, api, session, config
```

Each layer imports only from the ones below it. Inside a slice: `ui/`, `model/` (state and types), `api/` (requests), and `index.ts` for what others may use. A slice that has server code also has `server.ts`. More in [Frontend](./frontend).

## Adding something new

| You need                        | Do                                                                                                                                                                                      |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A new domain or part            | Ask. Then change `check_structure.py`, this page and [System](/architecture/system) together                                                                                            |
| A new file at the top of `app/` | Ask. It is nearly always a domain                                                                                                                                                       |
| A file over 400 lines           | Split `service.py` or `repository.py` by what it is about: `service_history.py`, `repository_history.py`. From the third service on, [a folder](#inside-a-domain). Never `service_2.py` |
