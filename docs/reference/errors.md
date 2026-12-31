---
description: 'Every error code the Melos API can return, and when.'
---

# Errors

Every `code` the API can return. Add a new one here with the change that adds it. The shape and the statuses are in [HTTP](/standards/http#errors).

| Code                     | Status   | When                                                                                                                                      |
| ------------------------ | -------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `VALIDATION_FAILED`      | 422      | The input doesn't fit. The message names the field, or says how to fix it                                                                 |
| `HTTP_ERROR`             | 404, 405 | No such address or method                                                                                                                 |
| `NOT_READY`              | 503      | The database, or Redis for live updates, isn't answering                                                                                  |
| `INTERNAL`               | 500      | A bug. The cause is in the log, under the `rid`                                                                                           |
| `UNAUTHORIZED`           | 401      | No session, or it ended                                                                                                                   |
| `LINK_EXPIRED`           | 410      | The sign-in link or invite was used or is too old                                                                                         |
| `REQUEST_EXPIRED`        | 410      | A coding agent's request to connect was answered or is older than 10 minutes                                                              |
| `TOO_MANY_LINKS`         | 429      | More than 5 an hour for one address                                                                                                       |
| `ORGANIZATION_NOT_FOUND` | 404      | Doesn't exist, or you aren't in it                                                                                                        |
| `<THING>_NOT_FOUND`      | 404      | `MEMBER_`, `TEAM_`, `INVITE_`, `UPDATE_`, `CONNECTION_`, `POST_`, `VERSION_`, `COMMENT_`, `LAUNCH_`, `NOTE_`, `VOICE_SAMPLE_`, `MESSAGE_` |
| `FORBIDDEN`              | 403      | Your role may not                                                                                                                         |
| `LAST_OWNER`             | 409      | It would leave nobody in charge                                                                                                           |
| `OWN_ROLE`               | 409      | Nobody changes their own role                                                                                                             |
| `ALREADY_MEMBER`         | 409      | Invited someone who is in                                                                                                                 |
| `CURSOR_NOT_FOUND`       | 404      | `offset_id` isn't in this list                                                                                                            |
| `POST_CHANGED`           | 409      | It changed since you opened it. The page asks for the post again and shows both                                                           |
| `POST_TOO_LONG`          | 422      | Over 3,000 characters when marking it posted                                                                                              |
| `NOT_YOUR_POST`          | 403      | Only the author does this                                                                                                                 |
| `TOO_MANY_REPLIES`       | 409      | A comment has 100 replies                                                                                                                 |
| `TOO_MANY_VOICE_SAMPLES` | 409      | You have 5                                                                                                                                |
| `TOO_MANY_NOTES`         | 409      | You have 100                                                                                                                              |
| `ACTION_NOT_FOUND`       | 404      |                                                                                                                                           |
| `ALREADY_POSTED`         | 409      | A draft for a post that is on LinkedIn                                                                                                    |
| `ALREADY_UNDONE`         | 409      |                                                                                                                                           |
| `ALREADY_WRITING`        | 409      | Melos is writing this post at the moment                                                                                                  |
| `CANNOT_UNDO`            | 409      | Something changed since, so undoing would lose it                                                                                         |
| `NOTHING_ASKED`          | 409      | The question of this post was already answered                                                                                            |
| `ALREADY_IN_LAUNCH`      | 409      | They already have a part in this launch                                                                                                   |
| `NO_FREE_DAY`            | 409      | They have a post on every day around the launch                                                                                           |
| `SAME_PART`              | 409      | Someone else in the launch already tells that                                                                                             |
| `TOO_MANY_PARTS`         | 409      | A launch has 8 posts                                                                                                                      |
| `WRITES_NO_POSTS`        | 409      | They turned off "Write posts for me"                                                                                                      |

The website itself adds `UNAUTHORIZED` (401) when there is no session, and `UNEXPECTED_RESPONSE` when the answer isn't ours.
