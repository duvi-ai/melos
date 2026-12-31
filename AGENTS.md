# AGENTS.md

Rules for anyone working in this repo, human or AI. Read this first, then the page it points to. Working inside `backend/` or `frontend/`? Read the `AGENTS.md` there too.

## What this repo is

Melos turns a team's finished work into LinkedIn posts. Coding agents send short updates over MCP, and each person has one private agent that plans and drafts posts in their voice.

Four promises that no change may break:

- It never posts, and never connects to LinkedIn.
- A person's own words are never overwritten.
- Chat and notes belong to one person. Nobody else can read them, admins included.
- One organization never sees anything of another.

## How to work

1. **Take one issue.** Do that and nothing else. `docs/contributing/roadmap.md` lists the big ones.
2. **Read the pages about the parts it touches** before writing code, above all "Things that bite" at their end.
3. **Look at the official docs** of any library you call. The versions here are newer than most models know. Never write a library call from memory.
4. **Copy the nearest existing code.** `backend/app/notes/` shows the shape of a domain.
5. **Stop and ask** when the issue is unclear, contradicts another page, or needs a table, setting, route, tool or dependency that `docs/` does not list. Do not decide it yourself.
6. **Prove it.** Do everything under "Done when" in the issue and paste the real output. "It should work" is not done.

## Non-negotiables

Breaking one gets the change rejected.

1. **Every route and MCP tool has a schema.** Bodies extend `Body`, which refuses unknown fields.
2. **No comments** in code or config, docstrings included. Names explain the code, `docs/` explains why. Only `.env.example` has them, for the people who fill it in.
3. **Tests in five areas only**, against a real database: organizations staying separate, private chat and notes, sign-in, the job queue, and the rules every table follows. See `docs/standards/testing.md`.
4. **No mocks, stubs, fake data or placeholders.** Build it for real, or leave it out and say so.
5. **No workarounds.** Fix the cause. Never silence a check to get past it.
6. **Nothing is kept in memory between requests.** State lives in PostgreSQL. Redis only carries live updates.
7. **No long dashes** anywhere: code, docs, prompts, commits.
8. **No dead code.** Delete what nothing uses.
9. **No extra scope.** No option, setting or fallback that the issue did not ask for.
10. **One response shape, one error shape.** `{ "data": ... }` and `{ "error": { "code", "message", "rid" } }`.
11. **Docs change with the code,** in the same pull request.
12. **Never write a secret** into code, compose files, workflows, docs or an issue.

`npm run check` enforces most of these.

## Where things are

| For                              | Read                              |
| -------------------------------- | --------------------------------- |
| How one request runs through it  | `docs/contributing/tour.md`       |
| Which files a change touches     | `docs/contributing/recipes.md`    |
| Where code goes                  | `docs/standards/structure.md`     |
| Routes, schemas, errors, paging  | `docs/standards/http.md`          |
| Models, migrations, transactions | `docs/standards/data.md`          |
| Settings, logs, scaling          | `docs/standards/runtime.md`       |
| Prompts, tools, model calls      | `docs/standards/ai.md`            |
| Screens                          | `docs/standards/design.md`        |
| Branches, commits, releases      | `docs/standards/git.md`           |
| Every table and column           | `docs/architecture/data-model.md` |
| How the agent works              | `docs/architecture/agent.md`      |
| MCP and sign-in for agents       | `docs/architecture/mcp.md`        |
| Why it is built this way         | `docs/architecture/decisions.md`  |
| Every route, setting and limit   | `docs/reference/`                 |

## Commands

| Task                    | Command                                                                             |
| ----------------------- | ----------------------------------------------------------------------------------- |
| Start everything        | `docker compose -f infrastructure/compose/docker-compose.dev.yml up --build --wait` |
| Reload code as you save | `docker compose -f infrastructure/compose/docker-compose.dev.yml watch`             |
| Every check             | `npm run check`                                                                     |
| Tests                   | `npm test`, with `DATABASE_URL` set as in `docs/contributing/local-setup.md`        |
| Format                  | `npm run format`                                                                    |
| Docs site               | `npm run docs`, checked with `npm run docs:build`                                   |

## Git

- One issue, one branch, one pull request. Branch `12-short-name`, from `main`.
- One line commits that end with the issue: `feat: save updates (#12)`. No trailers, no `Co-Authored-By`.
- Commit, push and open a pull request only when the person you work for asks.
