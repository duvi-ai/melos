---
description: 'Which files to change in Melos to add a field, a route, a job, a page, a setting or an AI provider.'
---

# Common Changes

Once you know your way around, most changes follow a familiar path through the code. This page lists the files for the common ones, in the order we change them. There is probably something similar in the code already, so start by copying its shape.

## Change a text on a screen

1. Search `frontend/` for the words.
2. Look at the page at 1440px and 390px, light and dark. [Design](/standards/design) has our way of writing.

## Change what the agent writes

1. Find the guide: `writing.md`, `planning.md` or `editing.md` in `backend/app/agent/skills/`, or a file in `backend/app/agent/prompts/`.
2. Change it, and try it with a real model on five cases, before and after. [Proving a change](/standards/ai#proving-a-change)
3. Put both results in the pull request, and say what got worse.

## Add a field to something

Say you want a note to have a second line for details.

1. `models.py`: the column.
2. A new migration: [Data](/standards/data#migrations) has the command. Never change one that exists.
3. `schemas.py`: what comes in and goes out, with its limits.
4. `service.py` and `repository.py`: save it.
5. `frontend/entities/<thing>/model/`: the type. Then the screen.
6. Docs: [Data Model](/architecture/data-model), and [Limits](/reference/limits) if it has one.

A new column or table needs a yes in an issue first.

## Add a route

1. `schemas.py`: a `Body` for what comes in, an `Out` for what goes out.
2. `service.py`: the rule. `repository.py`: the query, with `organization_id`.
3. `router.py`: one service call and the answer. [HTTP](/standards/http)
4. Docs: [Routes](/reference/routes), and [Errors](/reference/errors) for a new code.

`npm test` checks by itself that another organization gets a 404 from it.

## Add a job

1. `tasks.py` of the domain: a function with `@handles("thing.do", lane=...)` that calls a service.
2. Add the job in the service, in the same transaction as the change that needs it.
3. Make it safe to run twice, because one day it will. [Jobs](/architecture/jobs)

## Add a page

1. `frontend/app/(app)/<page>/page.tsx` and `loading.tsx`.
2. `frontend/views/<page>/`: the page itself.
3. `frontend/widgets/app-shell/nav.ts`: its place in the menu.
4. Try it empty, full, slow and failing. [Frontend](/standards/frontend)

## Add a setting

Please ask us first, because most settings turn out to need a good default instead. If we agree that it should be one, it belongs in these places: `backend/app/config.py`, `.env.example`, both compose files, and [Settings](/reference/settings).

## Add an AI provider

Many services speak the same language as OpenAI, so try setting `MODEL_BASE_URL` before you write any code. If that isn't enough, a provider is one new file in `backend/app/clients/model/`, and we ask that you try it with a real key. [A client](/standards/structure#a-client)
