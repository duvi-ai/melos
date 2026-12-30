# Settings

Environment variables, read once at the start. "Since" is the task that adds it. Nothing else may be configurable without a maintainer's yes.

## For whoever runs the server

| Name                             | Needed                   | What it is                                                                                                                                                                                                                                                           | Since                 |
| -------------------------------- | ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| `MELOS_VERSION`                  | Yes                      | The release to run, such as `0.2.0`                                                                                                                                                                                                                                  | Now                   |
| `PUBLIC_URL`                     | Yes                      | The address people open, with `https://` and no slash at the end. `http://` works only on `localhost`                                                                                                                                                                | Now                   |
| `SECRET_KEY`                     | Yes                      | Seals the session cookie. Changing it signs everyone out of the website                                                                                                                                                                                              | Now                   |
| `POSTGRES_PASSWORD`              | Yes                      | For the database container                                                                                                                                                                                                                                           | Now                   |
| `SMTP_HOST`                      | Yes                      | Your email server, such as `smtp.example.com`                                                                                                                                                                                                                        | Now                   |
| `SMTP_PORT`                      | Yes                      | `465` is encrypted from the start. Every other port starts plain and switches with STARTTLS, which `587` or a password makes a must                                                                                                                                  | Now                   |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | If it asks               | From your email provider, written as they are. Set both or neither                                                                                                                                                                                                   | Now                   |
| `MAIL_FROM`                      | Yes                      | `Melos <melos@example.com>`                                                                                                                                                                                                                                          | Now                   |
| `OWNER_EMAIL`                    | Yes                      | The only address that can sign in while there are no people. It sets up the first organization. Once someone is in, it does nothing                                                                                                                                  | Now                   |
| `MODEL`                          | For the agent            | `provider:model`. The provider is `anthropic`, `openai`, `google`, `vertex`, `openrouter` or `ollama`. Such as `openai:gpt-6-luna`. Without it everything but the agent works. After a change, run `python -m app.cli check-model`                                   | Now                   |
| `MODEL_API_KEY`                  | Not for Ollama or Vertex | The provider's key. `vertex:` uses the Google Cloud identity of the server, which needs the role Vertex AI User. Outside Google Cloud, give the backend and the worker the key file of a service account, and its path in `GOOGLE_APPLICATION_CREDENTIALS`           | Now                   |
| `MODEL_BASE_URL`                 | No                       | Where Ollama runs, such as `http://ollama:11434`, which it needs. Or another server that speaks like the provider, except for `vertex:`. With `openai:` the key may then be empty                                                                                    | Now                   |
| `MODEL_CONTEXT_TOKENS`           | No                       | How many tokens the model can read, 32000 or more. Melos knows this for most models, and `check-model` prints it. Set it for one it doesn't know, or to let a model in Ollama read more than 32,768, which takes more memory                                         | Now                   |
| `AGENT_MAX_ROUNDS`               | No                       | How often the agent may look things up for one reply, 1 to 50. 12 if missing. More takes longer and costs more                                                                                                                                                       | Now                   |
| `EMBEDDING_MODEL`                | No                       | `local:BAAI/bge-small-en-v1.5` if missing. Also `openai:...`, or `local:` and [another one FastEmbed has](https://qdrant.github.io/fastembed/examples/Supported_Models/), which is then downloaded at the first use. After a change, run `python -m app.cli reembed` | Now                   |
| `EMBEDDING_API_KEY`              | For OpenAI               | The key for an `openai:` model                                                                                                                                                                                                                                       | Now                   |
| `EMBEDDING_BASE_URL`             | No                       | Another server that speaks like OpenAI, for an `openai:` model. For Ollama: `http://ollama:11434/v1`. The key may then be empty                                                                                                                                      | Now                   |
| `S3_URL`                         | No                       | `https://key:secret@host/bucket?region=...`. Also `http://`, for a server on your own network. If missing, files go to a folder                                                                                                                                      | [15](/build/15-media) |

Web search needs one more. It is an [open question](/architecture/open-questions).

## Between the containers

Set in the compose files and the images. Nobody needs to change these.

| Name                   | Read by         | What it is                                             |
| ---------------------- | --------------- | ------------------------------------------------------ |
| `DATABASE_URL`         | Backend, worker | `postgresql+asyncpg://...`                             |
| `BACKEND_URL`          | Frontend        | `http://backend:8000`                                  |
| `FRONTEND_URL`         | Backend, worker | `http://frontend:3000`. Since [24](/build/24-graphics) |
| `REDIS_URL`            | Backend, worker |                                                        |
| `FASTEMBED_CACHE_PATH` | Backend, worker | Where the local embedding model is kept.               |

## In the app instead

What an organization decides is in Settings, not here: its name, time zone, writing rules and private words. What a person decides is in Profile.
