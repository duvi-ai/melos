# Errors

Every `code` the API can return. Add a new one here with the change that adds it. The shape and the statuses are in [HTTP](/standards/http#errors).

## Today

| Code                | Status   | When                                               |
| ------------------- | -------- | -------------------------------------------------- |
| `VALIDATION_FAILED` | 422      | The input doesn't fit. The message names the field |
| `HTTP_ERROR`        | 404, 405 | No such address or method                          |
| `NOT_READY`         | 503      | The database isn't answering                       |
| `INTERNAL`          | 500      | A bug. The cause is in the log, under the `rid`    |

The website itself adds `UNAUTHORIZED` (401) when there is no session, and `UNEXPECTED_RESPONSE` when the answer isn't ours.

## Planned

| Code                     | Status | When                                                                                                                   | Task                          |
| ------------------------ | ------ | ---------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| `UNAUTHORIZED`           | 401    | No session, or it ended                                                                                                | [02](/build/02-sign-in)       |
| `LINK_EXPIRED`           | 410    | The sign-in link or invite was used or is too old                                                                      | [02](/build/02-sign-in)       |
| `REQUEST_EXPIRED`        | 410    | The OAuth connection request expired or was already answered                                                           | [08](/build/08-oauth)         |
| `TOO_MANY_LINKS`         | 429    | More than 5 an hour for one address                                                                                    | [02](/build/02-sign-in)       |
| `ORGANIZATION_NOT_FOUND` | 404    | Doesn't exist, or you aren't in it                                                                                     | [03](/build/03-organizations) |
| `FORBIDDEN`              | 403    | Your role may not                                                                                                      | [03](/build/03-organizations) |
| `LAST_OWNER`             | 409    | It would leave nobody in charge                                                                                        | [03](/build/03-organizations) |
| `OWN_ROLE`               | 409    | Nobody changes their own role                                                                                          | [03](/build/03-organizations) |
| `ALREADY_MEMBER`         | 409    | Invited someone who is in                                                                                              | [03](/build/03-organizations) |
| `CURSOR_NOT_FOUND`       | 404    | `offset_id` isn't in this list                                                                                         | [03](/build/03-organizations) |
| `<THING>_NOT_FOUND`      | 404    | `UPDATE_`, `FEATURE_`, `POST_`, `COMMENT_`, `MEDIA_`, `NOTE_`, `LAUNCH_`, `CONNECTION_`, `MEMBER_`, `TEAM_`, `INVITE_` | Each                          |
| `POST_CHANGED`           | 409    | It changed since you opened it. The page asks for the post again and shows both                                        | [13](/build/13-posts)         |
| `POST_TOO_LONG`          | 422    | Over 3,000 characters when marking it posted                                                                           | [13](/build/13-posts)         |
| `NOT_YOUR_POST`          | 403    | Only the author does this                                                                                              | [13](/build/13-posts)         |
| `MEDIA_NOT_SUPPORTED`    | 422    | Not a kind of file we take, whatever its name says                                                                     | [15](/build/15-media)         |
| `MEDIA_TOO_LARGE`        | 413    |                                                                                                                        | [15](/build/15-media)         |
| `ALREADY_UNDONE`         | 409    |                                                                                                                        | [19](/build/19-drafting)      |
| `CANNOT_UNDO`            | 409    | Something changed since, so undoing would lose it                                                                      | [19](/build/19-drafting)      |
