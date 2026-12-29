# Settings

Environment variables, read once at the start. "Since" is the task that adds it. Nothing else may be configurable without a maintainer's yes.

## For whoever runs the server

| Name                | Needed           | What it is                                                                                                                                                                 | Since                   |
| ------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| `MELOS_VERSION`     | Yes              | The release to run, such as `0.2.0`                                                                                                                                        | Now                     |
| `PUBLIC_URL`        | Yes              | The address people open, with `https://` and no slash at the end                                                                                                           | Now                     |
| `SECRET_KEY`        | Yes              | Seals the session cookie. Changing it signs everyone out of the website                                                                                                    | Now                     |
| `POSTGRES_PASSWORD` | Yes              | For the database container                                                                                                                                                 | Now                     |
| `SMTP_URL`          | Yes              | `smtps://user:password@host:465`, or `smtp://` on port 587. With a password in it, `smtp://` refuses to go on without STARTTLS                                             | [02](/build/02-sign-in) |
| `MAIL_FROM`         | Yes              | `Melos <melos@example.com>`                                                                                                                                                | [02](/build/02-sign-in) |
| `MODEL`             | For the agent    | `provider:model`. The provider is `anthropic`, `openai`, `google_genai`, `openrouter` or `ollama`. Without it everything but the agent works, and Settings tells admins so | [10](/build/10-model)   |
| `MODEL_API_KEY`     | Not for Ollama   | The provider's key                                                                                                                                                         | [10](/build/10-model)   |
| `MODEL_BASE_URL`    | No               | Another address that speaks the same language as the provider, or where Ollama runs                                                                                        | [10](/build/10-model)   |
| `EMBEDDING_MODEL`   | No               | `local:BAAI/bge-small-en-v1.5` if missing. Also `openai:...`, which uses `EMBEDDING_API_KEY`                                                                               | [11](/build/11-search)  |
| `EMBEDDING_API_KEY` | Not for `local:` |                                                                                                                                                                            | [11](/build/11-search)  |
| `S3_URL`            | No               | `https://key:secret@host/bucket?region=...`. Also `http://`, for a server on your own network. If missing, files go to a folder                                            | [15](/build/15-media)   |

Web search needs one more. It is an [open question](/architecture/open-questions).

## Between the containers

Set in the compose files. Nobody needs to change these.

| Name                   | Read by         | What it is                                                            |
| ---------------------- | --------------- | --------------------------------------------------------------------- |
| `DATABASE_URL`         | Backend, worker | `postgresql+asyncpg://...`                                            |
| `BACKEND_URL`          | Frontend        | `http://backend:8000`                                                 |
| `FRONTEND_URL`         | Backend, worker | `http://frontend:3000`. Since [23](/build/23-graphics)                |
| `REDIS_URL`            | Backend, worker | Since [05](/build/05-live-updates)                                    |
| `FASTEMBED_CACHE_PATH` | Backend, worker | Where the local embedding model is kept. Since [11](/build/11-search) |

## In the app instead

What an organization decides is in Settings, not here: its name, time zone, writing rules and private words. What a person decides is in Profile.
