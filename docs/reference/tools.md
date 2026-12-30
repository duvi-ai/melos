# Tools

The exact names and inputs. Who the caller is comes from the sign-in or the job, so it is never an input. The texts here are a first version. Changing one needs a [try with a real model](/standards/ai#proving-a-change).

## For coding agents

At `PUBLIC_URL/mcp`. The texts live in `backend/app/mcp/tools.py`. An input that doesn't fit is refused with the reason, so the agent can correct it.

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

| Tool            | Input                                                                                                                                                    | Task                     |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ |
| `look_up`       | `in`: `updates`, `posts`, `chat` or `notes`. Optional: `query`, `person`, `feature`, `from`, `to`, `close_to` (an update's id), `not_in_a_post`, `state` | [17](/build/17-agent)    |
| `open_skill`    | `name`: `planning`, `writing`, `editing` or `launches`                                                                                                   | [17](/build/17-agent)    |
| `remember`      | `note`, or `note_id` with a new `note`, or `note_id` with `forget`                                                                                       | [17](/build/17-agent)    |
| `write`         | `post_id`, and `request` with what to do differently                                                                                                     | [19](/build/19-drafting) |
| `edit`          | `post_id`, and `changes`: up to 10 of `find` and `replace`                                                                                               | [19](/build/19-drafting) |
| `plan`          | A new post: `topic`, `angle`, `day`, `reason`, `update_ids`. Or a move: `post_id`, `day`, `reason`                                                       | [20](/build/20-planning) |
| `search_web`    | `query`                                                                                                                                                  | [22](/build/22-web)      |
| `read_page`     | `url`, `question`                                                                                                                                        | [22](/build/22-web)      |
| `make_graphic`  | `post_id`, `template`, and the words for it                                                                                                              | [23](/build/23-graphics) |
| `look_at_image` | `media_id`                                                                                                                                               | [23](/build/23-graphics) |

`chat` and `notes` search only the person's own. A tool is offered only when it can work: without a search setting there is no `search_web`.

The draft run has `look_up` and `save_draft`, with either `text` and `update_ids`, or `question`.
