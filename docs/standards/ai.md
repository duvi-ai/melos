---
description: 'Rules for prompts, tools and model calls in Melos, and which AI providers were tried.'
---

# AI

Rules for everything that talks to a model. How the agent works is in [The Agent](/architecture/agent).

## Calling a model

- **Only `clients/model/` and `clients/embeddings/` know LangChain.** The rest of the code uses our own small types.
- **One file for each provider,** named after it. Something only Claude has, such as the marker for its prompt cache, stays in Claude's file. [Clients](./structure#a-client)
- **Never write a model's name into the code.** It comes from `MODEL`.
- **Everything calls a model through `agent/service.py`,** with a purpose. The purpose sets the limits, and every call leaves a row.
- **`Rules` hold only what never changes.** What rarely changes goes into the first message after them, and what is new each time goes last, so the beginning can be reused. [The order](/architecture/agent#what-it-sees)
- **Within one run, only add to the end,** and keep the list of tools the same. A changed beginning is read and paid for again, and Claude refuses it.
- **Work out sizes from the model,** with `read_room`. Never write down how much a model can read.
- **Turn the library's retries off** with `max_retries=0`. [The queue retries](/architecture/jobs#when-a-job-fails).
- Every call for a person has a timeout, a limit on its output, and a row in `model_calls`.
- **Never call a model with a transaction open.** [Data](./data#transactions)

## What comes back is input from outside

- **Check it like a request.** Structured answers go through a Pydantic schema. If it doesn't fit, ask once more and say what was wrong. Then stop.
- **An id from a model may be invented.** Look it up in the person's organization.
- **The model never says who it is working for.** The user and organization come from the job. No tool has a `user_id` input.
- **A limit the model must keep is checked in code.** "At most 3,000 characters" in a prompt is a wish.

## Tools

```python
class MovePost(Body):
    post_id: Annotated[UUID, Field(description="The post to move")]
    day: Annotated[date, Field(description="The new day, such as 2027-01-06")]
    reason: Annotated[str, Field(max_length=200, description="Why this day, in one sentence")]
```

- One file per tool: its input, its description, and one call to a service.
- **The description is a prompt.** Say what it does, when to use it and when not to.
- **An error is an instruction.** Not "Invalid input", but "`find` is in the post twice. Include more words around it." The same goes for finding nothing: say which limits were on and what to try next.
- **Answer short.** Return what helps the next step, with ids. Not whole rows, and at most 20 items.
- Tool names and descriptions are prompts too, so changing one needs a try with a real model.

## Prompts and skills

- They are Markdown files in `agent/prompts/` and `agent/skills/`, never text inside Python.
- Write to a person who is good at this and new here. Say what to do rather than what not to do, with the reason, and show a few different examples rather than ten rules.
- **What rarely changes comes first,** and nothing that changes each time, such as the time or a name, goes above it. That is what the cheaper price for a repeated beginning depends on.
- Text from people, updates or the web goes inside a marked block that names its source.
- No names of real people or companies in an example.

## Proving a change

A prompt can't be proven by reading it, and we don't test it with a fake model.

1. Run the change with a real model on at least five real cases, among them the one that made you change it.
2. Put the before and after in the pull request, with the model's name.
3. Say what got worse. Something usually does.

Never use a real customer's text for this in a public pull request.

## Cost

- Pass the model as little as it needs. More text costs more and is [read less well](https://www.trychroma.com/research/context-rot).
- Code decides whether there is anything to do before a model is called. The morning check calls none on a good day.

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

## Things that bite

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
- **OpenAI's summaries of thinking** need a verified organization. Asking for one without that is a 400 for the whole call, so we leave it out.
- **Sources of a web search:** LangChain gives the sources of each provider in one form, as `citation` annotations in `content_blocks`. Its package for OpenRouter drops them.
- **Google asks for its strip of searches to be shown** with an answer from a Gemini API key. Take it from `grounding_metadata` and change nothing in it.
- **The model's own form of a reply** must go back unchanged within one run, because thinking is signed. `FromModel.original` carries it. Never save it: another model can't read it.
- **`usage_metadata` is missing with some servers,** and in a stream it comes at the end. Save null, not zero.
- **A schema answer** works differently for each provider. `with_structured_output` picks a way. Small models still get it wrong, which is what the one more try is for.
- **Never log the messages.** [Logs](/standards/runtime#logs)

## What we have tried

December 2026, with `langchain-openai` 1.8.11, `-google-genai` 4.6.1, `-anthropic` 1.9.3, `-openrouter` 0.3.1 and `-ollama` 1.2.0.

| Provider                   | Tried with a real model                                                    | Only its errors                                                              |
| -------------------------- | -------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| OpenAI, `gpt-6-luna`       | Everything. 10,411 of 10,425 tokens came from the cache on the second call |                                                                              |
| Google, `gemini-3.8-flash` | Everything. It reported no cached tokens on two calls in a row             |                                                                              |
| Vertex, `gemini-3.8-flash` | Everything, and a chat with tools                                          | No identity, a wrong one, no role, no network, a wrong name                  |
| Ollama, `qwen3:1.7b`       | Writing and forms. This small model filled its tool in wrongly             |                                                                              |
| Claude                     |                                                                            | A wrong key and no connection for real, the rest from the documented answers |
| OpenRouter                 |                                                                            | The same                                                                     |

The web, January 2027: `gemini-3.8-flash` and `gpt-5.4-mini` searched, opened the pages they were given and named their sources. For Claude we only checked what we send and how we read the documented answer.

Do you have a key for Claude or OpenRouter? [Tell us how it goes](https://github.com/duvi-ai/melos/issues/104).
