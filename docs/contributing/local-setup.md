---
description: 'Run Melos on your laptop with Docker, see changes as you save, and run the checks.'
---

# Local Setup

By the end of this page you will have all of Melos running on your laptop, with its own database and its own inbox, and you will be signed in to it. It takes about ten minutes, and most of that is waiting for downloads.

## You need

|                                                               | Version      | For                                                       |
| ------------------------------------------------------------- | ------------ | --------------------------------------------------------- |
| Docker with Compose                                           | A recent one | Running everything                                        |
| Node                                                          | 24 or newer  | Checks, docs, and the frontend in your editor             |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | A recent one | Checks and tests of the backend. It brings its own Python |

You don't need an account, a key or a password to start. The one thing that won't work out of the box is the agent, because it needs a model. When you get to that, put `MODEL`, such as `openai:gpt-6-luna`, and `MODEL_API_KEY` in a file called `infrastructure/compose/.env`, which git ignores. Then run the start command below again.

## Start it

```bash
git clone https://github.com/duvi-ai/melos.git
cd melos
npm install
npm install --prefix frontend
uv sync --project backend
docker compose -f infrastructure/compose/docker-compose.dev.yml up --build --wait
```

Open [localhost:3000](http://localhost:3000). It should show the sign-in page. [localhost:3000/status](http://localhost:3000/status) says "Melos is running" when the website, the API and the database reach each other.

To get in, ask for a sign-in link for `you@example.com`. No email ever leaves your laptop. They all land in [Mailpit](http://localhost:8025), a small local inbox, where you can open the link. Because the database is still empty, you will be asked to set up the first organization.

::: tip Shorter commands
In your terminal, for this session: `export COMPOSE_FILE=infrastructure/compose/docker-compose.dev.yml`. After that, `docker compose up`, `logs` and `down` are enough. The commands below assume it.
:::

| Runs at                                             | What                                                                   |
| --------------------------------------------------- | ---------------------------------------------------------------------- |
| [localhost:3000](http://localhost:3000)             | The website, and `/mcp` for coding agents                              |
| [localhost:8000/ready](http://localhost:8000/ready) | The API                                                                |
| `localhost:5433`                                    | PostgreSQL. User and database `melos`, password `only-for-this-laptop` |

## While you work

| To                                 | Run                                                           |
| ---------------------------------- | ------------------------------------------------------------- |
| See changes as you save            | `docker compose watch`                                        |
| Read the logs                      | `docker compose logs -f backend`                              |
| Look in the database               | `docker compose exec postgres psql -U melos`                  |
| Run new migrations                 | `docker compose up --build migrate`                           |
| Rebuild after a dependency changed | `docker compose up --build --wait`                            |
| Stop                               | `docker compose down`                                         |
| Start over with an empty database  | `docker compose down --volumes`. This deletes your local data |

## Before you ask for a review

```bash
npm run check
DATABASE_URL=postgresql+asyncpg://melos:only-for-this-laptop@localhost:5433/melos npm test
npm run docs:build
```

The tests create a database of their own and remove it afterwards, so whatever you have set up locally is safe.

## When it doesn't work

| You see                                     | Do                                                                                                |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `port is already allocated`                 | Something else uses 3000, 8000 or 5433. `docker ps` shows other containers                        |
| "The API is not answering"                  | `docker compose logs backend`, then `docker compose ps -a`. If `migrate` failed, its log says why |
| `Module not found` after switching branches | Rebuild. The dependencies are part of the image                                                   |
| `relation ... does not exist`               | A migration didn't run: `docker compose up --build migrate`                                       |
| Checks can't find `uv` or `npx`             | Run them from the root of the repo, after the three installs above                                |

Once you are signed in, [the tour of the code](./tour) is the best next stop.
