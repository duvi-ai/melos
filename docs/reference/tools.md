---
description: 'The exact names and inputs of the Melos MCP tools and of its own agent.'
---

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

| Tool                  | Input                                                                                                                                                                          |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `look_up`             | `what`: `updates`, `posts`, `chat`, `launches`, `people` or `samples`. Optional: `query`, `person`, `feature`, `since`, `until`, `state`, and `post_id` to read one post whole |
| `search_web`          | `question`, and up to 5 `links`. Only where [the provider can](/architecture/agent#reading-the-web)                                                                            |
| `read_pages`          | `question` and up to 5 `links`. Only in a comment                                                                                                                              |
| `open_skill`          | `name`: `planning`, `writing`, `editing` or `launches`                                                                                                                         |
| `write`               | A new post: `topic` and `update_ids`. Or an old one: `post_id`. Optional: `request`, what the person wants from it                                                             |
| `edit`                | `post_id`, `changes`: up to 10 of `find` and `replace`, and `summary`: what it did, in a few words, for History and the chat                                                   |
| `plan`                | A new post: `topic`, `angle`, `day`, `reason`, `update_ids`. Or a move: `post_id`, `day`, `reason`. No `reason` when the person chose the day                                  |
| `update_post`         | `post_id` and one of `topic`, `posted` and `deleted`                                                                                                                           |
| `comment`             | `do`: `add`, `reply`, `change`, `delete`, `done` or `reopen`, `post_id`, and then `comment_id` or `text`                                                                       |
| `add_launch`          | `name`, `day` and `facts`                                                                                                                                                      |
| `update_launch`       | `launch_id`, and what changes of `name`, `day` and `facts`. Or `delete`, or `plan_again`                                                                                       |
| `update_launch_part`  | `launch_id`, `person`, and `do`: `add`, `leave_out`, or `change` with a `topic` or a `day`                                                                                     |
| `remember`            | `note`, or `note_id` with a new `note`, or `note_id` with `forget`                                                                                                             |
| `update_profile`      | Any of `name`, `time_zone`, `job_title`, `about`, `banned_words` and `writes_posts`. Or `add_sample`, or `delete_sample_id`                                                    |
| `delete_update`       | `update_id`, one the person sent                                                                                                                                               |
| `update_organization` | Any of `name`, `time_zone`, `writing_rules` and `private_words`                                                                                                                |
| `update_member`       | `person`, and any of `role`, `team` and `job_title`                                                                                                                            |
| `update_team`         | A new one: `name`. Or `team` with a new `name`, or with `delete`                                                                                                               |

Who may use one is the same as on the page: launches are for a lead, an admin or the owner, and the last three for an admin or the owner.

`chat` and `samples` are only the person's own. Their notes are always in front of the agent, so there is nothing to look up. `look_up` explains an empty result: which limits were on, and what to try next.

The draft run has `look_up` and `save_draft`, with `text` and `update_ids`, a `question`, or both. It takes a `topic` too, which is used only when the post has none. A [wake](/architecture/agent#what-wakes-it) has `look_up`, `plan` and `finish`, with an optional `message`. A [request in a comment](/architecture/agent#a-request-in-a-comment) has `look_up`, `read_pages`, `remember`, `plan`, `write` and `edit`, and `answer`: `text`, optional `is_question`, and `others`, one `text` for each other `comment_id` it dealt with.
