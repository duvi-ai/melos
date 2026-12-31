# Tools

The exact names and inputs. Who the caller is comes from the sign-in or the job, so it is never an input. The texts here are a first version. Changing one needs a [try with a real model](/standards/ai#proving-a-change).

## For coding agents

At `PUBLIC_URL/mcp`. The texts live in `backend/app/mcp/tools.py`. An input that doesn't fit is refused with the reason, so the agent can correct it.

What every agent reads when it connects, from `backend/app/mcp/server.py`:

> Melos keeps short updates about finished work, for everyone in the organization to read. When you finish something a colleague would want to know, such as a fix, a new feature or a decision, call send_update once before your last message, without being asked. Send nothing for an answered question, unfinished work or a change nobody would notice. Look at list_features before send_update, so one feature keeps one name. An update is always sent as the person who connected you.

Claude Code follows it. Codex only uses it as a label for the tools, so the Connections page gives people one line for its `AGENTS.md`.

### `send_update`

| Input      |                                                                                  |
| ---------- | -------------------------------------------------------------------------------- |
| `feature`  | The feature's name, up to 60 characters. Use one from `list_features` if it fits |
| `headline` | One plain sentence, up to 160 characters                                         |
| `detail`   | Optional. One or two more sentences, up to 600 characters                        |

> Tell the organization what was finished, in one or two plain sentences. Everyone in the organization can read it.
>
> Send: finished work, a decision and why, a problem and how it ended.
> Leave out: code, passwords and keys, customer names, private numbers.
>
> Good: "Call handover now checks who is free before it promises a person."
> Bad: "Fixed bug in handover.js for Acme, see the attached log."
>
> Call it once when something is finished, not while you work.

Answers "Saved" and the feature it went to. The same headline and detail from the same person within 24 hours changes nothing and gives the same answer, so an agent that tries again does no harm.

### `list_features`

> The names of the features in use, most recently used first, at most 100.

No input. Read only.

### `search_updates`

| Input     |                                                              |
| --------- | ------------------------------------------------------------ |
| `query`   | Optional. What to look for                                   |
| `feature` | Optional. A name from `list_features`                        |
| `person`  | Optional. A name, or a part of one. Also of someone who left |
| `since`   | Optional. The first day, as `2026-12-30`                     |

> Find what anyone in the organization finished, at most 20. With a query, by its words and its meaning, best first. Without one, newest first.

Each line has the day, person, feature, headline and detail. Read only.

## For Melos's agent

Built in the tasks named here.

| Tool            | Input                                                                                                                                         | Task                     |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ |
| `look_up`       | `what`: `updates`, `posts` or `chat`. Optional: `query`, `person`, `feature`, `since`, `until`, `state`, and `post_id` to read one post whole | Now                      |
| `open_skill`    | `name`: `planning`, `writing`, `editing` or `launches`                                                                                        | Now                      |
| `remember`      | `note`, or `note_id` with a new `note`, or `note_id` with `forget`                                                                            | Now                      |
| `write`         | A new post: `topic` and `update_ids`. Or an old one: `post_id`. Optional: `request`, what the person wants from it                            | Now                      |
| `edit`          | `post_id`, `changes`: up to 10 of `find` and `replace`, and `summary`: what it did, in a few words, for History and the chat                  | Now                      |
| `plan`          | A new post: `topic`, `angle`, `day`, `reason`, `update_ids`. Or a move: `post_id`, `day`, `reason`. No `reason` when the person chose the day | Now                      |
| `search_web`    | `query`                                                                                                                                       | [23](/build/23-web)      |
| `read_page`     | `url`, `question`                                                                                                                             | [23](/build/23-web)      |
| `make_graphic`  | `post_id`, `template`, and the words for it                                                                                                   | [24](/build/24-graphics) |
| `look_at_image` | `media_id`                                                                                                                                    | [24](/build/24-graphics) |

`chat` searches only the person's own. Their notes are always in front of the agent, so there is nothing to look up. `look_up` explains an empty result: which limits were on, and what to try next. A tool is offered only when it can work: without a search setting there is no `search_web`.

The draft run has `look_up` and `save_draft`, with either `text` and `update_ids`, or `question`. A [wake](/architecture/agent#what-wakes-it) has `look_up`, `plan` and `finish`, with an optional `message`.
