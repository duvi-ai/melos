---
description: 'Follow one update through the Melos code: MCP, service, database, worker and screen.'
---

# A Tour of the Code

This page follows one update through the whole codebase, from the coding agent that sends it to the screen of a colleague who reads it. It is the update from [how it works](/guide/how-it-works): Riya fixed an import, and her colleague Maya has the Updates page open.

Keep your editor open next to this page and look at each file as we get to it. They are short.

```mermaid
sequenceDiagram
    participant C as Coding agent
    participant M as mcp/tools.py
    participant S as updates/service.py
    participant D as PostgreSQL
    participant W as Worker
    participant B as Browser
    C->>M: send_update
    M->>S: send
    S->>D: the update and two jobs, in one transaction
    Note over S,B: after the commit
    S-->>B: "an update changed"
    B->>D: asks for the list again, through the API
    W->>D: takes the jobs
```

Four folders matter for this tour. `backend/app/` holds the API, the MCP server and the worker, all written in Python with FastAPI. `frontend/` is the website, built with Next.js. `infrastructure/` has the Docker files, and `docs/` has the pages you are reading.

## The MCP tool

The update arrives in `backend/app/mcp/tools.py`, in a function called `send_update`. There is very little in it. It finds out who is calling and hands the update to a service. What makes a coding agent send something at all is the text in `INSTRUCTIONS`, in `backend/app/mcp/server.py`. The longer texts in `tools.py` tell it how to write the update.

Reading and deleting updates on the website goes through `backend/app/updates/router.py` instead, which calls the same service. That way a rule can't be enforced in one place and forgotten in the other.

## The service

The service is `backend/app/updates/service.py`, and the function to read is `send`. It first checks whether Riya sent exactly the same update within the last 24 hours, because coding agents sometimes try again. Then it finds the feature the update belongs to, or creates it, and saves the update.

It also creates up to two jobs. One asks for the update to be prepared for search, and the other asks Riya's agent to have a look in half an hour. Finally it tells every open browser in the organization that something changed.

You won't find any SQL in this file. Services hold the rules, and repositories hold the queries.

## The database

The queries are in `backend/app/updates/repository.py`. Its queries take an `organization_id`, except for the few jobs that work across all organizations, whose names end in `_everywhere`. This matters because a forgotten filter wouldn't cause an error. It would quietly show one company the data of another.

The update and its two jobs are saved in a single transaction, so either all of them exist or none do. This is also the reason our job queue is an ordinary table in PostgreSQL. If it were a separate system, one of the two could fail while the other succeeded. You can read the longer version in [Decisions](/architecture/decisions#postgresql-as-the-job-queue).

## The worker

The jobs are picked up by the worker, `backend/app/worker.py`. It runs the same code as the API and does everything that would keep a person waiting. The first job leads to `backend/app/search/tasks.py`, which works out what the update means so that people can find it later in their own words.

Half an hour later the second job leads to `backend/app/agent/tasks.py`, and from there to `agent/runs/wakes.py`, where Riya's agent decides whether this would make a good post. [The Agent](/architecture/agent) describes how.

Workers are allowed to crash. If one disappears in the middle of a job, another one notices and starts it again, and [Jobs](/architecture/jobs) explains how it does that without doing anything twice.

## The screen

Maya has the Updates page open. The route for it is `frontend/app/(app)/updates/page.tsx`. When she opened it, that file read the first updates on the server and handed them to the view in `frontend/views/updates/`, so the page arrived complete.

What keeps it fresh is `model/use-update-feed.ts` in the same view. The line with `useSignal('update', ...)` is listening for the message our service sent a moment ago. That message says only that something changed, not what, so the page asks the API for the list again, and the API checks once more what Maya is allowed to see. Riya's update appears at the top, without anyone reloading the page.

Two more folders are worth knowing before you build a screen of your own. `frontend/entities/update/` describes what an update looks like and where to get it, and `frontend/shared/ui/` has the buttons, rows and fields we already made.

## Try it yourself

Start Melos with [local setup](./local-setup), connect your coding agent under **Connections**, and ask it to send an update while you have the Updates page open in another window. Once you have seen it arrive, start `docker compose watch`, change a sentence in `SEND_UPDATE` in `mcp/tools.py`, reconnect your coding agent and ask it what the tool says now.

When you are ready to write something of your own, look at `backend/app/notes/` first. It is the smallest complete part of Melos, with one table, a few queries, four rules and four routes, and most new things can start as a copy of its shape.
