---
description: 'Every route of the Melos API.'
---

# Routes

Every route of the API. The browser reaches them at `/api/backend/...`.

`O` stands for `/organizations/{organization_id}`. Its routes answer 404 to anyone who isn't in that organization.

## Without signing in

| Route                  | Does                                                                               |
| ---------------------- | ---------------------------------------------------------------------------------- |
| `GET /ready`           | 200 if the database answers                                                        |
| `POST /auth/links`     | Emails a sign-in link. 204 for a known and an unknown address, 429 after 5 an hour |
| `POST /auth/sessions`  | Turns a link's token into a session                                                |
| `POST /invites/look`   | Takes a token. The organization's name and who invited                             |
| `POST /invites/accept` | Takes a token. Joins, and gives a session for the invited address                  |

## The signed-in person

| Route                                                     | Does                                               |
| --------------------------------------------------------- | -------------------------------------------------- |
| `DELETE /auth/sessions/current`                           | Signs out                                          |
| `GET /me`, `PATCH /me`                                    | Name, time zone, and the organizations they are in |
| `POST /organizations`                                     | A new one, with them as owner                      |
| `GET /connect/{request_id}`, `POST /connect/{request_id}` | What a coding agent asks for, and Allow or Cancel  |

## Organization and people

| Route                                                      | Who                                   |
| ---------------------------------------------------------- | ------------------------------------- |
| `GET O`, `PATCH O`                                         | All, admins                           |
| `DELETE O`                                                 | Owners                                |
| `GET O/members?query=&team_id=`                            | All                                   |
| `PATCH O/members/{user_id}`                                | Admins. Owners, for admins and owners |
| `DELETE O/members/{user_id}`                               | The same, or yourself to leave        |
| `GET`, `POST O/invites`, `DELETE O/invites/{invite_id}`    | Admins. The list comes in pages       |
| `GET`, `POST O/teams`, `PATCH`, `DELETE O/teams/{team_id}` | All read, admins change               |
| `GET O/events`                                             | All. The live connection              |

`GET O` also has `problems` for admins: what they should fix, `REEMBED_NEEDED` after `EMBEDDING_MODEL` was changed, and `EMBEDDING_FAILING` when an update has waited over 10 minutes for its embedding.

## Work

| Route                                                 | Does                                                                                                                                                      |
| ----------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET O/features`                                      |                                                                                                                                                           |
| `GET O/updates?query=&feature_id=&user_id=&from=&to=` | Newest first, in pages, each with the `posts` it is in. With `query`, the best 20 by words, meaning, feature and sender                                   |
| `GET O/updates/{update_id}`, `DELETE`                 | Deleting is for the sender                                                                                                                                |
| `GET O/updates/{update_id}/close`                     | The update, and up to eight others that are close, each with a `score` from 0 to 100, which of the others it is `linked` to, and up to two `further` ones |
| `GET O/connections`, `POST`                           | Your own. `POST` makes a personal key and shows it once                                                                                                   |
| `PATCH`, `DELETE O/connections/{connection_id}`       |                                                                                                                                                           |

## Posts

Only the author changes a post. Everyone in the organization reads it and comments. For a post in a launch, see [Launches](#launches).

| Route                                                                 | Does                                                                                                                                                                         |
| --------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET O/posts?from=&to=&user_id=&team_id=`                             | Everything planned in those days, at most 6 weeks, all at once, each with its open `comment_count`. For Write and Calendar                                                   |
| `GET O/posts?query=&user_id=&state=`                                  | The list of all posts, newest first by `created_at`, in pages. With `query`, the best 20. `state=deleted` for your own deleted ones                                          |
| `POST O/posts`                                                        | An empty one, or one with a topic, a day and up to 25 `update_ids` it is written from                                                                                        |
| `GET O/posts/{post_id}`, `PATCH`, `DELETE`                            | `PATCH` changes the topic or the day                                                                                                                                         |
| `PUT O/posts/{post_id}/text`                                          | Saves the text. `based_on` is the `version_id` and `updated_at` the page last saw, or `null` before the first text.                                                          |
| `POST O/posts/{post_id}/copied`, `/posted`, `/not-posted`, `/recover` |                                                                                                                                                                              |
| `GET O/posts/{post_id}/history`                                       | The author only. Versions and what happened to the post in one list, newest first, in pages, each with who did it                                                            |
| `POST O/posts/{post_id}/versions/{version_id}/restore`                |                                                                                                                                                                              |
| `GET O/posts/{post_id}/comments`, `POST`                              | The first comments, newest first, in pages. Each brings all its replies, oldest first, and the reactions with who made them. `@melos` in the author's own comment asks Melos |
| `POST O/comments/{comment_id}/replies`                                | Also opens it again                                                                                                                                                          |
| `PATCH O/comments/{comment_id}`, `DELETE`                             | Only your own                                                                                                                                                                |
| `PUT O/comments/{comment_id}/reactions/{kind}`, `DELETE`              | Your own reaction. Twice is the same as once                                                                                                                                 |
| `POST O/comments/{comment_id}/done`, `/reopen`                        | The author of the post, on a first comment                                                                                                                                   |
| `GET O/bell`                                                          | What waits for you, newest first, in pages, and `opened_at`                                                                                                                  |
| `POST O/bell/opened`                                                  | Clears the count                                                                                                                                                             |

## Launches

Everyone reads them. A lead, an admin or the owner changes them. Every answer is the whole launch with its posts, and whether Melos `is_planning` or `has_failed`. While it plans, `considered` lists the people whose updates it decides from, and `retry_at` is the time of the next try when the model isn't answering.

| Route                                                    | Does                                                                                                         |
| -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `GET O/launches`, `POST`                                 | By day, the latest first, in pages. `POST` takes `name`, `day` and `facts`, and Melos starts to share it out |
| `GET O/launches/{launch_id}`, `PATCH`, `DELETE`          | `PATCH` changes the name, the day or the facts                                                               |
| `POST O/launches/{launch_id}/plan`                       | Shares it out again after that failed, or tries now instead of at `retry_at`. Twice is the same as once      |
| `POST O/launches/{launch_id}/people`                     | Adds one `user_id` on their first free day                                                                   |
| `PATCH O/launches/{launch_id}/posts/{post_id}`, `DELETE` | Changes what someone tells (`topic`) or the `day`, or leaves them out                                        |

## You and your agent

| Route                                                                        | Does                                                                                                                                                                                                                                                                         |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST O/posts/{post_id}/answer`                                              | Answers the question of a post, and starts its draft again                                                                                                                                                                                                                   |
| `GET O/profile`, `PATCH`                                                     | Your job, about, banned words, and whether Melos writes posts for you                                                                                                                                                                                                        |
| `GET O/voice-samples`, `POST`, `PATCH O/voice-samples/{sample_id}`, `DELETE` | Only your own, five at most, oldest first                                                                                                                                                                                                                                    |
| `GET O/notes`, `POST`, `PATCH O/notes/{note_id}`, `DELETE`                   | Only your own, 100 at most, newest first                                                                                                                                                                                                                                     |
| `GET O/messages`, `POST`                                                     | Your chat, newest first, in pages, each message with its actions, the `sources` and `suggestions` of a web search, and whether its reply `failed`, and `opened_at`. `POST` takes `text`, the open `post_id`, and a `send_key` you make up. The same key twice is one message |
| `GET O/messages/writing`                                                     | The words so far of a running reply, its thinking, what it is doing, and the number of the last piece                                                                                                                                                                        |
| `POST O/messages/opened`                                                     | Clears the dot on the chat button                                                                                                                                                                                                                                            |
| `POST O/messages/{message_id}/retry`                                         | After "Unable to reply". Twice is the same as once                                                                                                                                                                                                                           |
| `POST O/actions/{action_id}/undo`                                            | Takes back a change Melos made, while nothing else changed the same thing since. `CANNOT_UNDO` if it did, or if this kind has no way back                                                                                                                                    |

## For coding agents

At the root, because the [MCP spec](https://modelcontextprotocol.io/specification/latest/basic/authorization) says where. These follow the standards' own shapes, not ours.

| Route                                                             |
| ----------------------------------------------------------------- |
| `/mcp`                                                            |
| `GET /.well-known/oauth-protected-resource/mcp`                   |
| `GET /.well-known/oauth-authorization-server`                     |
| `GET /oauth/authorize`, `POST /oauth/token`, `POST /oauth/revoke` |

## Not reachable from outside

| Route          | On       |
| -------------- | -------- |
| `GET /healthz` | Frontend |
