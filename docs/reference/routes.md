# Routes

Every route of the API. "Since" is the task that adds it. The browser reaches them at `/api/backend/...`.

`O` stands for `/organizations/{organization_id}`. Its routes answer 404 to anyone who isn't in that organization.

## Without signing in

| Route                  | Does                                                                               | Since                         |
| ---------------------- | ---------------------------------------------------------------------------------- | ----------------------------- |
| `GET /ready`           | 200 if the database answers                                                        | Now                           |
| `POST /auth/links`     | Emails a sign-in link. 204 for a known and an unknown address, 429 after 5 an hour | Now                           |
| `POST /auth/sessions`  | Turns a link's token into a session                                                | Now                           |
| `POST /invites/look`   | Takes a token. The organization's name and who invited                             | [03](/build/03-organizations) |
| `POST /invites/accept` | Takes a token. Joins, and gives a session for the invited address                  | [03](/build/03-organizations) |

## The signed-in person

| Route                                                     | Does                                               | Since                         |
| --------------------------------------------------------- | -------------------------------------------------- | ----------------------------- |
| `DELETE /auth/sessions/current`                           | Signs out                                          | Now                           |
| `GET /me`, `PATCH /me`                                    | Name, time zone, and the organizations they are in | Now                           |
| `POST /organizations`                                     | A new one, with them as owner                      | [03](/build/03-organizations) |
| `GET /connect/{request_id}`, `POST /connect/{request_id}` | What a coding agent asks for, and Allow or Cancel  | [08](/build/08-oauth)         |

## Organization and people

| Route                                                      | Who                                   | Since                         |
| ---------------------------------------------------------- | ------------------------------------- | ----------------------------- |
| `GET O`, `PATCH O`                                         | All, admins                           | [03](/build/03-organizations) |
| `DELETE O`                                                 | Owners                                | [03](/build/03-organizations) |
| `GET O/members?query=&team_id=`                            | All                                   | [03](/build/03-organizations) |
| `PATCH O/members/{user_id}`                                | Admins. Owners, for admins and owners | [03](/build/03-organizations) |
| `DELETE O/members/{user_id}`                               | The same, or yourself to leave        | [03](/build/03-organizations) |
| `GET`, `POST O/invites`, `DELETE O/invites/{invite_id}`    | Admins                                | [03](/build/03-organizations) |
| `GET`, `POST O/teams`, `PATCH`, `DELETE O/teams/{team_id}` | All read, admins change               | [03](/build/03-organizations) |
| `GET O/events`                                             | All. The live connection              | [05](/build/05-live-updates)  |

`GET O` also has `problems` for admins: what they should fix, such as `MODEL_BLOCKED` and `REEMBED_NEEDED`. Task [10](/build/10-model) adds it.

## Work

| Route                                                 | Does                                                    | Since                   |
| ----------------------------------------------------- | ------------------------------------------------------- | ----------------------- |
| `GET O/features`                                      |                                                         | [06](/build/06-updates) |
| `GET O/updates?query=&feature_id=&user_id=&from=&to=` |                                                         | [06](/build/06-updates) |
| `GET O/updates/{update_id}`, `DELETE`                 | Deleting is for the sender                              | [06](/build/06-updates) |
| `GET O/updates/{update_id}/close`                     | The closest others                                      | [11](/build/11-search)  |
| `GET O/connections`, `POST`                           | Your own. `POST` makes a personal key and shows it once | [07](/build/07-mcp)     |
| `PATCH`, `DELETE O/connections/{connection_id}`       |                                                         | [07](/build/07-mcp)     |

## Posts

Only the author changes a post. Everyone in the organization reads it and comments.

| Route                                                                            | Does                                                                                                     | Since                    |
| -------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | ------------------------ |
| `GET O/posts?from=&to=&user_id=&team_id=`                                        | Everything planned in those days, at most 6 weeks, all at once. For Write and Calendar                   | [13](/build/13-posts)    |
| `GET O/posts?query=&user_id=&state=`                                             | The list of all posts, newest first by `created_at`, in pages. `state=deleted` for your own deleted ones | [13](/build/13-posts)    |
| `POST O/posts`                                                                   | An empty one, or one with a topic and a day                                                              | [13](/build/13-posts)    |
| `GET O/posts/{post_id}`, `PATCH`, `DELETE`                                       | `PATCH` changes the topic or the day                                                                     | [13](/build/13-posts)    |
| `PUT O/posts/{post_id}/text`                                                     | Saves the text and media, with `based_on`                                                                | [13](/build/13-posts)    |
| `POST O/posts/{post_id}/copied`, `/posted`, `/not-posted`, `/recover`            |                                                                                                          | [13](/build/13-posts)    |
| `GET O/posts/{post_id}/history`                                                  | The author only                                                                                          | [13](/build/13-posts)    |
| `POST O/posts/{post_id}/versions/{version_id}/restore`                           |                                                                                                          | [13](/build/13-posts)    |
| `GET O/posts/{post_id}/comments`, `POST`                                         |                                                                                                          | [13](/build/13-posts)    |
| `POST O/comments/{comment_id}/done`, `/reopen`, `DELETE O/comments/{comment_id}` |                                                                                                          | [13](/build/13-posts)    |
| `POST O/media`, `GET O/media/{media_id}`, `PATCH`                                | Upload, the file itself, its description                                                                 | [15](/build/15-media)    |
| `POST O/graphics`, `PATCH O/graphics/{media_id}`                                 | Makes a graphic from a template and words, or changes its words                                          | [23](/build/23-graphics) |

## You and your agent

| Route                                                                         | Does                                                                                 | Since                      |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | -------------------------- |
| `POST O/posts/{post_id}/answer`                                               | Answers the question of a post, and starts its draft again                           | [19](/build/19-drafting)   |
| `GET O/profile`, `PATCH`                                                      | Job, about, banned words, posting days, reminder, messages first                     | [16](/build/16-profile)    |
| `GET O/voice-samples`, `POST`, `DELETE O/voice-samples/{id}`                  |                                                                                      | [16](/build/16-profile)    |
| `GET O/notes`, `POST`, `PATCH O/notes/{note_id}`, `DELETE`                    |                                                                                      | [16](/build/16-profile)    |
| `GET O/messages`, `POST`                                                      | Your chat, each message with its actions. `POST` takes `text` and the open `post_id` | [17](/build/17-agent)      |
| `GET O/messages/writing`                                                      | The words so far of a running reply, and the number of the last piece                | [17](/build/17-agent)      |
| `POST O/messages/opened`                                                      | For the dot on the chat button                                                       | [18](/build/18-chat)       |
| `POST O/messages/{message_id}/retry`                                          | After "Unable to reply"                                                              | [17](/build/17-agent)      |
| `POST O/actions/{action_id}/undo`                                             |                                                                                      | [19](/build/19-drafting)   |
| `GET O/bell`, `POST O/bell/opened`                                            |                                                                                      | [14](/build/14-write-page) |
| `GET O/launches`, `POST`, `GET O/launches/{launch_id}`, `PATCH`, `DELETE`     | Leads and up change                                                                  | [24](/build/24-launches)   |
| `GET O/launches/{launch_id}/suggestions`, `PUT O/launches/{launch_id}/people` | Leads and up                                                                         | [24](/build/24-launches)   |

## For coding agents

At the root, because the [MCP spec](https://modelcontextprotocol.io/specification/latest/basic/authorization) says where. These follow the standards' own shapes, not ours.

| Route                                                             | Since                 |
| ----------------------------------------------------------------- | --------------------- |
| `/mcp`                                                            | [07](/build/07-mcp)   |
| `GET /.well-known/oauth-protected-resource/mcp`                   | [07](/build/07-mcp)   |
| `GET /.well-known/oauth-authorization-server`                     | [08](/build/08-oauth) |
| `GET /oauth/authorize`, `POST /oauth/token`, `POST /oauth/revoke` | [08](/build/08-oauth) |

## Not reachable from outside

| Route                     | On                              | Since                    |
| ------------------------- | ------------------------------- | ------------------------ |
| `GET /healthz`            | Frontend                        | Now                      |
| `POST /internal/graphics` | Frontend, called by the backend | [23](/build/23-graphics) |
