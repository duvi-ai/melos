# Local Setup

From nothing to a running Melos on your laptop.

## You need

|                                                               | Version      | For                                                       |
| ------------------------------------------------------------- | ------------ | --------------------------------------------------------- |
| Docker with Compose                                           | A recent one | Running everything                                        |
| Node                                                          | 24 or newer  | Checks, docs, and the frontend in your editor             |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | A recent one | Checks and tests of the backend. It brings its own Python |

No account, key or password is needed to start. From task 10 on, the agent needs a `MODEL` and its key, in `infrastructure/compose/.env`, which git ignores. Everything else still works without.

## Start it

```bash
git clone https://github.com/duvi-ai/melos.git
cd melos
npm install
npm install --prefix frontend
uv sync --project backend
docker compose -f infrastructure/compose/docker-compose.dev.yml up --build --wait
```

Open [localhost:3000](http://localhost:3000). It should say "Melos is running", which means the website, the API and the database reach each other.

To get in, ask for a sign-in link for `you@example.com`. Every email lands in [Mailpit](http://localhost:8025), and none is really sent. On an empty database that address sets up the first organization.

::: tip Shorter commands
In your terminal, for this session: `export COMPOSE_FILE=infrastructure/compose/docker-compose.dev.yml`. After that, `docker compose up`, `logs` and `down` are enough. The commands below assume it.
:::

| Runs at                                             | What                                                                   |
| --------------------------------------------------- | ---------------------------------------------------------------------- |
| [localhost:3000](http://localhost:3000)             | The website, and later the address for coding agents                   |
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

The tests make their own database on that server and drop it after. They don't touch your data.

## When it doesn't work

| You see                                     | Do                                                                                                |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `port is already allocated`                 | Something else uses 3000, 8000 or 5433. `docker ps` shows other containers                        |
| "The API is not answering"                  | `docker compose logs backend`, then `docker compose ps -a`. If `migrate` failed, its log says why |
| `Module not found` after switching branches | Rebuild. The dependencies are part of the image                                                   |
| `relation ... does not exist`               | A migration didn't run: `docker compose up --build migrate`                                       |
| Checks can't find `uv` or `npx`             | Run them from the root of the repo, after the three installs above                                |
