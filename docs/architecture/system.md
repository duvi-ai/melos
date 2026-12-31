---
description: 'The containers Melos runs, how a request travels, and what happens when one breaks.'
---

# What Runs

Six containers. The API, the worker and MCP are the same code and the same image.

```mermaid
flowchart TD
    B[Browser] --> P[Proxy<br>Caddy]
    CA[Coding agents] --> P
    P -->|pages, /api| F[Frontend<br>Next.js]
    F -->|private network| API[Backend<br>FastAPI]
    P -->|/mcp, /oauth| API
    API --> PG[(PostgreSQL<br>data and jobs)]
    W[Worker<br>same image] --> PG
    API <-->|signals only| R[(Redis)]
    W -->|signals only| R
    W --> AI[AI provider]
    W --> SMTP[Email server]
```

| Container  | Does                                                            | Reachable from the internet              |
| ---------- | --------------------------------------------------------------- | ---------------------------------------- |
| `frontend` | Pages, and the only thing a browser talks to                    | Yes                                      |
| `backend`  | The API, MCP and sign-in for coding agents                      | Only `/mcp`, `/oauth` and `/.well-known` |
| `worker`   | Everything slow: the agent, email, embeddings                   | No                                       |
| `postgres` | All data, and the job queue                                     | No                                       |
| `proxy`    | Caddy. One address for everything, and the only one with a port | Yes                                      |
| `redis`    | Live updates. Losing it loses nothing                           | No                                       |

Two copies of the frontend, backend or worker must be able to run side by side, so none of them keeps anything between requests.

## Why the browser never talks to the API

The frontend keeps the person's token in a sealed, httpOnly cookie and adds it on the server. A script on the page can't read it. Everything goes through one route, `app/api/backend/[...path]`.

## Three doors, one house

The website, coding agents and Melos's own agent all change the same data. They call the same services, so a rule can't be true at one door and forgotten at another.

```mermaid
flowchart LR
    R[router.py<br>the website] --> S[service.py]
    M[mcp/tools.py<br>coding agents] --> S
    T[agent/tools/<br>Melos's agent] --> S
    J[tasks.py<br>jobs] --> S
    S --> Q[repository.py] --> D[(PostgreSQL)]
```

## When something breaks

| What breaks      | What people notice                                                                       | What is lost                  |
| ---------------- | ---------------------------------------------------------------------------------------- | ----------------------------- |
| The AI provider  | Drafts wait, and a reply says it was unable to. Editing, comments and copying still work | Nothing                       |
| A worker         | A delay of up to two minutes                                                             | Nothing. The job starts again |
| Redis            | Pages stop refreshing by themselves. Replies appear in one piece                         | Nothing                       |
| PostgreSQL       | An error page. Coding agents are told to try again                                       | Nothing that was saved        |
| The email server | Sign-in links arrive late                                                                | Nothing                       |

## Hosted and self-hosted

It is one codebase with no hosted-only code and no licence check. A hosted Melos is a normal install with its own settings. Its address, secrets and server files live in a private repo, never in this one.
