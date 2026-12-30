# Settings

Environment variables, read once at the start. "Since" is the task that adds it. Nothing else may be configurable without a maintainer's yes.

## For whoever runs the server

| Name                             | Needed           | What it is                                                                                                                                                                                                                                                                                           | Since                 |
| -------------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| `MELOS_VERSION`                  | Yes              | The release to run, such as `0.2.0`                                                                                                                                                                                                                                                                  | Now                   |
| `PUBLIC_URL`                     | Yes              | The address people open, with `https://` and no slash at the end. `http://` works only on `localhost`                                                                                                                                                                                                | Now                   |
| `SECRET_KEY`                     | Yes              | Seals the session cookie. Changing it signs everyone out of the website                                                                                                                                                                                                                              | Now                   |
| `POSTGRES_PASSWORD`              | Yes              | For the database container                                                                                                                                                                                                                                                                           | Now                   |
| `SMTP_HOST`                      | Yes              | Your email server, such as `smtp.example.com`                                                                                                                                                                                                                                                        | Now                   |
| `SMTP_PORT`                      | Yes              | `465` is encrypted from the start. Every other port starts plain and switches with STARTTLS, which `587` or a password makes a must                                                                                                                                                                  | Now                   |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | If it asks       | From your email provider, written as they are. Set both or neither                                                                                                                                                                                                                                   | Now                   |
| `MAIL_FROM`                      | Yes              | `Melos <melos@example.com>`                                                                                                                                                                                                                                                                          | Now                   |
| `OWNER_EMAIL`                    | Yes              | The only address that can sign in while there are no people. It sets up the first organization. Once someone is in, it does nothing                                                                                                                                                                  | Now                   |
| `MODEL`                          | For the agent    | `provider:model`. The provider is `anthropic`, `openai`, `google_genai`, `openrouter` or `ollama`. Without it everything but the agent works, and Settings tells admins so                                                                                                                           | [10](/build/10-model) |
| `MODEL_API_KEY`                  | Not for Ollama   | The provider's key                                                                                                                                                                                                                                                                                   | [10](/build/10-model) |
| `MODEL_BASE_URL`                 | No               | Another address that speaks the same language as the provider, or where Ollama runs                                                                                                                                                                                                                  | [10](/build/10-model) |
| `EMBEDDING_MODEL`                | No               | `local:BAAI/bge-small-en-v1.5` if missing. Also `openai:...`, which uses `EMBEDDING_API_KEY`, or `local:` and [another one FastEmbed has](https://qdrant.github.io/fastembed/examples/Supported_Models/), which is then downloaded at the first use. After a change, run `python -m app.cli reembed` | Now                   |
| `EMBEDDING_API_KEY`              | Not for `local:` |                                                                                                                                                                                                                                                                                                      | Now                   |
| `S3_URL`                         | No               | `https://key:secret@host/bucket?region=...`. Also `http://`, for a server on your own network. If missing, files go to a folder                                                                                                                                                                      | [15](/build/15-media) |

Web search needs one more. It is an [open question](/architecture/open-questions).

## Between the containers

Set in the compose files and the images. Nobody needs to change these.

| Name                   | Read by         | What it is                                             |
| ---------------------- | --------------- | ------------------------------------------------------ |
| `DATABASE_URL`         | Backend, worker | `postgresql+asyncpg://...`                             |
| `BACKEND_URL`          | Frontend        | `http://backend:8000`                                  |
| `FRONTEND_URL`         | Backend, worker | `http://frontend:3000`. Since [23](/build/23-graphics) |
| `REDIS_URL`            | Backend, worker |                                                        |
| `FASTEMBED_CACHE_PATH` | Backend, worker | Where the local embedding model is kept.               |

## In the app instead

What an organization decides is in Settings, not here: its name, time zone, writing rules and private words. What a person decides is in Profile.
