# Routes

Every route of the API. "Since" is the task that adds it. The browser reaches them at `/api/backend/...`.

`O` stands for `/organizations/{organization_id}`. Its routes answer 404 to anyone who isn't in that organization.

## Without signing in

| Route                  | Does                                                                               | Since |
| ---------------------- | ---------------------------------------------------------------------------------- | ----- |
| `GET /ready`           | 200 if the database answers                                                        | Now   |
| `POST /auth/links`     | Emails a sign-in link. 204 for a known and an unknown address, 429 after 5 an hour | Now   |
| `POST /auth/sessions`  | Turns a link's token into a session                                                | Now   |
| `POST /invites/look`   | Takes a token. The organization's name and who invited                             | Now   |
| `POST /invites/accept` | Takes a token. Joins, and gives a session for the invited address                  | Now   |

## The signed-in person

| Route                                                     | Does                                               | Since |
| --------------------------------------------------------- | -------------------------------------------------- | ----- |
| `DELETE /auth/sessions/current`                           | Signs out                                          | Now   |
| `GET /me`, `PATCH /me`                                    | Name, time zone, and the organizations they are in | Now   |
| `POST /organizations`                                     | A new one, with them as owner                      | Now   |
| `GET /connect/{request_id}`, `POST /connect/{request_id}` | What a coding agent asks for, and Allow or Cancel  | Now   |

## Organization and people

| Route                                                      | Who                                   | Since |
| ---------------------------------------------------------- | ------------------------------------- | ----- |
| `GET O`, `PATCH O`                                         | All, admins                           | Now   |
| `DELETE O`                                                 | Owners                                | Now   |
| `GET O/members?query=&team_id=`                            | All                                   | Now   |
| `PATCH O/members/{user_id}`                                | Admins. Owners, for admins and owners | Now   |
| `DELETE O/members/{user_id}`                               | The same, or yourself to leave        | Now   |
| `GET`, `POST O/invites`, `DELETE O/invites/{invite_id}`    | Admins. The list comes in pages       | Now   |
| `GET`, `POST O/teams`, `PATCH`, `DELETE O/teams/{team_id}` | All read, admins change               | Now   |
| `GET O/events`                                             | All. The live connection              | Now   |

`GET O` also has `problems` for admins: what they should fix, `REEMBED_NEEDED` after `EMBEDDING_MODEL` was changed, and `EMBEDDING_FAILING` when an update has waited over 10 minutes for its embedding. Task [10](/build/10-model) adds `MODEL_BLOCKED`.

## Work

| Route                                                 | Does                                                                                                                    | Since |
| ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ----- |
| `GET O/features`                                      |                                                                                                                         | Now   |
| `GET O/updates?query=&feature_id=&user_id=&from=&to=` | Newest first, in pages, each with the `posts` it is in. With `query`, the best 20 by words, meaning, feature and sender | Now   |
| `GET O/updates/{update_id}`, `DELETE`                 | Deleting is for the sender                                                                                              | Now   |
| `GET O/updates/{update_id}/close`                     | The update, and up to eight others that are close, each with a `score` from 0 to 100                                    | Now   |
| `GET O/connections`, `POST`                           | Your own. `POST` makes a personal key and shows it once                                                                 | Now   |
| `PATCH`, `DELETE O/connections/{connection_id}`       |                                                                                                                         | Now   |

## Posts

Only the author changes a post. Everyone in the organization reads it and comments.

| Route                                                                 | Does                                                                                                                                                      | Since                    |
| --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ |
| `GET O/posts?from=&to=&user_id=&team_id=`                             | Everything planned in those days, at most 6 weeks, all at once. For Write and Calendar                                                                    | Now                      |
| `GET O/posts?query=&user_id=&state=`                                  | The list of all posts, newest first by `created_at`, in pages. With `query`, the best 20. `state=deleted` for your own deleted ones                       | Now                      |
| `POST O/posts`                                                        | An empty one, or one with a topic, a day and up to 25 `update_ids` it is written from                                                                     | Now                      |
| `GET O/posts/{post_id}`, `PATCH`, `DELETE`                            | `PATCH` changes the topic or the day                                                                                                                      | Now                      |
| `PUT O/posts/{post_id}/text`                                          | Saves the text. `based_on` is the `version_id` and `updated_at` the page last saw, or `null` before the first text. Media come with [15](/build/15-media) | Now                      |
| `POST O/posts/{post_id}/copied`, `/posted`, `/not-posted`, `/recover` |                                                                                                                                                           | Now                      |
| `GET O/posts/{post_id}/history`                                       | The author only. Versions and what happened to the post in one list, newest first, in pages                                                               | Now                      |
| `POST O/posts/{post_id}/versions/{version_id}/restore`                |                                                                                                                                                           | Now                      |
| `GET O/posts/{post_id}/comments`, `POST`                              | The first comments, newest first, in pages. Each brings all its replies, oldest first, and the reactions with who made them                               | Now                      |
| `POST O/comments/{comment_id}/replies`                                | Also opens it again                                                                                                                                       | Now                      |
| `PATCH O/comments/{comment_id}`, `DELETE`                             | Only your own                                                                                                                                             | Now                      |
| `PUT O/comments/{comment_id}/reactions/{kind}`, `DELETE`              | Your own reaction. Twice is the same as once                                                                                                              | Now                      |
| `POST O/comments/{comment_id}/done`, `/reopen`                        | The author of the post, on a first comment                                                                                                                | Now                      |
| `GET O/bell`                                                          | What waits for you, newest first, in pages, and `opened_at`                                                                                               | Now                      |
| `POST O/bell/opened`                                                  | Clears the count                                                                                                                                          | Now                      |
| `POST O/media`, `GET O/media/{media_id}`, `PATCH`                     | Upload, the file itself, its description                                                                                                                  | [15](/build/15-media)    |
| `POST O/graphics`, `PATCH O/graphics/{media_id}`                      | Makes a graphic from a template and words, or changes its words                                                                                           | [24](/build/24-graphics) |

## You and your agent

| Route                                                                         | Does                                                                                                                                                                                                                       | Since                    |
| ----------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ |
| `POST O/posts/{post_id}/answer`                                               | Answers the question of a post, and starts its draft again                                                                                                                                                                 | [19](/build/19-drafting) |
| `GET O/profile`, `PATCH`                                                      | Your job, about, banned words, and whether Melos writes posts for you                                                                                                                                                      | Now                      |
| `GET O/voice-samples`, `POST`, `PATCH O/voice-samples/{sample_id}`, `DELETE`  | Only your own, five at most, oldest first                                                                                                                                                                                  | Now                      |
| `GET O/notes`, `POST`, `PATCH O/notes/{note_id}`, `DELETE`                    | Only your own, 100 at most, newest first                                                                                                                                                                                   | Now                      |
| `GET O/messages`, `POST`                                                      | Your chat, newest first, in pages, each message with its actions and whether its reply `failed`, and `opened_at`. `POST` takes `text`, the open `post_id`, and a `send_key` you make up. The same key twice is one message | Now                      |
| `GET O/messages/writing`                                                      | The words so far of a running reply, what it is doing, and the number of the last piece                                                                                                                                    | Now                      |
| `POST O/messages/opened`                                                      | Clears the dot on the chat button                                                                                                                                                                                          | Now                      |
| `POST O/messages/{message_id}/retry`                                          | After "Unable to reply". Twice is the same as once                                                                                                                                                                         | Now                      |
| `POST O/actions/{action_id}/undo`                                             |                                                                                                                                                                                                                            | [19](/build/19-drafting) |
| `GET O/launches`, `POST`, `GET O/launches/{launch_id}`, `PATCH`, `DELETE`     | Leads and up change                                                                                                                                                                                                        | [25](/build/25-launches) |
| `GET O/launches/{launch_id}/suggestions`, `PUT O/launches/{launch_id}/people` | Leads and up                                                                                                                                                                                                               | [25](/build/25-launches) |

## For coding agents

At the root, because the [MCP spec](https://modelcontextprotocol.io/specification/latest/basic/authorization) says where. These follow the standards' own shapes, not ours.

| Route                                                             | Since |
| ----------------------------------------------------------------- | ----- |
| `/mcp`                                                            | Now   |
| `GET /.well-known/oauth-protected-resource/mcp`                   | Now   |
| `GET /.well-known/oauth-authorization-server`                     | Now   |
| `GET /oauth/authorize`, `POST /oauth/token`, `POST /oauth/revoke` | Now   |

## Not reachable from outside

| Route                     | On                              | Since                    |
| ------------------------- | ------------------------------- | ------------------------ |
| `GET /healthz`            | Frontend                        | Now                      |
| `POST /internal/graphics` | Frontend, called by the backend | [24](/build/24-graphics) |
