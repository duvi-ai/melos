# 10 Calling a Model

**Goal:** one place that can call any provider, says clearly what went wrong, and records what it cost. Nothing uses it yet.

## Read first

- [AI](/standards/ai), [When a job fails](/architecture/jobs#when-a-job-fails)
- LangChain on [models](https://docs.langchain.com/oss/python/langchain/models)
- Your provider's own page on caching the beginning of a prompt

Add only the packages for Anthropic, OpenAI, Google, OpenRouter and Ollama. Google's also reaches Vertex AI. `langchain` itself brings a graph library we don't use.

## Build

1. **Settings** `MODEL`, `MODEL_API_KEY`, `MODEL_BASE_URL`. A wrong `MODEL` stops the start, and says what is right. No `MODEL` is fine: the agent is off.
2. **`clients/model/`,** with our own types and [one file for each provider](/standards/structure#a-client): `anthropic.py`, `openai.py`, `google.py`, `vertex.py`, `openrouter.py` and `ollama.py`. Its `__init__.py` picks one from `MODEL`:

   | Function                            | For                                                      |
   | ----------------------------------- | -------------------------------------------------------- |
   | `stream(purpose, messages, tools)`  | The agent. Gives words as they come, then the tool calls |
   | `answer(purpose, messages, schema)` | The helpers. Gives a checked Pydantic object             |

3. **The errors** from `jobs/errors.py`, and three of our own that carry what the call used: `Refused`, `CutOff` and `Unfit`.
4. **A purpose sets the limits:** how hard the model thinks, how long it may write and how long it may take. They are in `clients/model/types.py`.
5. **Migration `0008_model_calls`** in `agent/`, and `agent/service.py`, which wraps the two functions and saves one row for each call, also for a failed one. `clients/` stays free of the database. Everything calls a model through `agent/service.py`.
6. **`python -m app.cli check-model`:** makes three small calls, one to write, one with a tool and one with a schema, and says in plain words what works. This is what people run first when nothing answers. It calls `clients/model/` directly, because it has no organization to save a row for.
7. **`MODEL_BLOCKED` in `problems`** of `GET O`, for admins, and a line for it in Settings. `agent.clean` deletes old `model_calls`.

## Which error means what

| What happened                                                         | We raise                                                     |
| --------------------------------------------------------------------- | ------------------------------------------------------------ |
| 429, asked too often                                                  | `TryLater`, with the wait the provider names                 |
| 408, 5xx, no connection, a reply that broke off, or no answer in time | `Outside`                                                    |
| 401, 403, 404, 402, an empty account                                  | `Blocked`, with what an admin must do                        |
| The model refused                                                     | `Refused`, which the caller shows to the person              |
| It reached its length limit                                           | `CutOff`. Never save what came so far as if it were finished |
| It answered with nothing, or in the wrong form twice                  | `Unfit`                                                      |
| 400, too long                                                         | Nothing special. It is our bug                               |

## Traps

- **LangChain tries again by itself** unless `max_retries=0`. For OpenRouter that isn't enough: its own package then tries for up to an hour. It needs `retries` set to none.
- **The packages for OpenRouter and Ollama don't raise LangChain's errors.** We looked at versions 0.3.1 and 1.2.0. Turn theirs into ours in their own files. Google's raises its network errors as they are, and says 400 for a wrong key.
- **An empty account can look like "called too often".** OpenAI sends 429 for both. Read the code in the error. Trying again for days doesn't fill an account.
- **`retry-after`** is on the provider's own error, not on LangChain's. It may be missing, a number, or a date.
- **The cache marker is only for Claude.** It goes at the end of the rules, so nothing that changes may stand in them. Others cache by themselves, or not at all.
- **Thinking counts as output.** With a tight limit a model thinks, and then has nothing left to write with.
- **How hard to think** can be set for some models only. LangChain's profile of a model says which. If it doesn't know the model, leave the setting out. Only Gemini is different: every one since version 3 takes a level, and one LangChain doesn't know yet is newer than that. Left out, `gemini-helium` thinks at `high`.
- **Vertex AI drops a key without a word** if it also gets a project or a location. We give it the server's identity and never a key.
- **Finding that identity can take seconds** where there is none, so `connect` runs in a thread.
- **The newest Gemini models are not for every project on Vertex AI.** It then refuses with a 403, and not on every call: seven of eight for `gemini-helium`, none for `gemini-3.8-flash`. One call that works proves little.
- **Ollama drops the beginning of a text that is too long** and says nothing. Check the size before sending.
- **A server that only speaks like OpenAI** may ignore `max_completion_tokens`. Ollama does. Send it `max_tokens`, and ask for the token counts.
- **The model's own form of a reply** must go back unchanged within one run, because thinking is signed. `FromModel.original` carries it. Never save it: another model can't read it.
- **`usage_metadata` is missing with some servers,** and in a stream it comes at the end. Save null, not zero.
- **A schema answer** works differently for each provider. `with_structured_output` picks a way. Small models still get it wrong, which is what the one more try is for.
- **Never log the messages.** [Logs](/standards/runtime#logs)

## Done when

- [x] `check-model` works with at least two providers and with Ollama. Paste all three. Say which ones you couldn't try.
- [x] With a wrong key, a wrong model name and no network, it says what to do, in one sentence each.
- [x] A stream arrives in pieces, not all at the end.
- [x] Two calls with the same long beginning: the second row in `model_calls` shows cached tokens, with a provider that reports them.
- [x] `grep -rn langchain backend/app` finds only `clients/`.

## What we found

December 2026, with `langchain-openai` 1.8.11, `-google-genai` 4.6.1, `-anthropic` 1.9.3, `-openrouter` 0.3.1 and `-ollama` 1.2.0.

| Provider                   | Tried with a real model                                                    | Only its errors                                                              |
| -------------------------- | -------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| OpenAI, `gpt-6-luna`       | Everything. 10,411 of 10,425 tokens came from the cache on the second call |                                                                              |
| Google, `gemini-3.8-flash` | Everything. It reported no cached tokens on two calls in a row             |                                                                              |
| Vertex, `gemini-3.8-flash` | Everything, and a chat with tools                                          | No identity, a wrong one, no role, no network, a wrong name                  |
| Ollama, `qwen3:1.7b`       | Writing and forms. This small model filled its tool in wrongly             |                                                                              |
| Claude                     |                                                                            | A wrong key and no connection for real, the rest from the documented answers |
| OpenRouter                 |                                                                            | The same                                                                     |

Whoever has a key for Claude or OpenRouter: run `check-model` and tell us in an issue.
