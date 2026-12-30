# 10 Calling a Model

**Goal:** one place that can call any provider, says clearly what went wrong, and records what it cost. Nothing uses it yet.

## Read first

- [AI](/standards/ai), [When a job fails](/architecture/jobs#when-a-job-fails)
- LangChain on [models](https://docs.langchain.com/oss/python/langchain/models)
- Your provider's own page on caching the beginning of a prompt

Add `langchain` and the packages for Anthropic, OpenAI, Google, OpenRouter and Ollama.

## Build

1. **Settings** `MODEL`, `MODEL_API_KEY`, `MODEL_BASE_URL`. A wrong `MODEL` stops the start, and says what is right. No `MODEL` is fine: the agent is off.
2. **`clients/model/`,** with our own types and [one file for each provider](/standards/structure#a-client): `anthropic.py`, `openai.py`, `google.py`, `openrouter.py` and `ollama.py`. Its `__init__.py` picks one from `MODEL`:

   | Function                            | For                                                      |
   | ----------------------------------- | -------------------------------------------------------- |
   | `stream(purpose, messages, tools)`  | The agent. Gives words as they come, then the tool calls |
   | `answer(purpose, messages, schema)` | The helpers. Gives a checked Pydantic object             |

3. **The errors** from `jobs/errors.py`.
4. **Migration `0008_model_calls`** in `agent/`, and `agent/service.py`, which wraps the two functions and saves one row for each call, also for a failed one. `clients/` stays free of the database. Everything calls a model through `agent/service.py`.
5. **`python -m app.cli check-model`:** makes one small call of each kind, with a tool and with a schema, and says in plain words what works. This is what people run first when nothing answers. It calls `clients/model/` directly, because it has no organization to save a row for.
6. **`MODEL_BLOCKED` in `problems`** of `GET O`, for admins, and a line for it in Settings. `jobs.clean` also deletes old `model_calls`.

## Which error means what

| LangChain raises                                                               | We raise                                            |
| ------------------------------------------------------------------------------ | --------------------------------------------------- |
| `ModelRateLimitError`                                                          | `TryLater`, with the wait the provider names        |
| `ModelAPIError`, `ModelConnectionError`, `ModelTimeoutError`                   | `Outside`                                           |
| `ModelAuthenticationError`, `ModelPermissionDeniedError`, `ModelNotFoundError` | `Blocked`, with what an admin must do               |
| `ContextOverflowError`, `ModelInvalidRequestError`                             | Nothing special. It is our bug                      |
| `ModelRefusalError`                                                            | Its own error, which the caller shows to the person |

## Traps

- **LangChain tries again by itself** unless `max_retries=0`. Ollama's class has no such setting.
- **The packages for OpenRouter and Ollama don't raise the errors above.** We looked at versions 0.3.1 and 1.2.0. Turn theirs into ours yourself, in their own files.
- **An empty account can look like "called too often".** Some providers send 429 for both. Read the provider's own code in the error, such as `insufficient_quota`. Trying again for days doesn't fill an account.
- **`retry-after`** is on the provider's own error, not on LangChain's. It may be missing, a number, or a date.
- **The cache marker is only for Claude.** Put it at the end of what doesn't change. Others cache by themselves, or not at all.
- **`usage_metadata` is missing with some models,** Ollama's for one, and in a stream it comes at the end. Save null, not zero.
- **A schema answer** works differently for each provider. `with_structured_output` picks a way. Small models still get it wrong, which is what the one more try is for.
- **Never log the messages.** [Logs](/standards/runtime#logs)

## Done when

- [ ] `check-model` works with at least two providers and with Ollama. Paste all three. Say which ones you couldn't try.
- [ ] With a wrong key, a wrong model name and no network, it says what to do, in one sentence each.
- [ ] A stream arrives in pieces, not all at the end.
- [ ] Two calls with the same long beginning: the second row in `model_calls` shows cached tokens, with a provider that reports them.
- [ ] `grep -rn langchain backend/app` finds only `clients/`.
