# Data Model

Every table and column of version 1. A task creates the tables it needs, in its own migration. Need something that isn't here? Ask first, then change this page in the same pull request.

## Shared by every table

- `id` is a UUID that sorts by time, made by the database. `created_at` and `updated_at` are set by `Timestamped`.
- Every table marked **org** has `organization_id`, not null, deleted with the organization. An index starts with it, or with the parent the rows belong to, such as `post_id`. [Why](/architecture/decisions#indexes-start-with-the-parent)
- Text columns with a fixed set of values are `TEXT` with a `CHECK`, never a PostgreSQL enum.
- Times are `TIMESTAMPTZ` in UTC. A planned day is a `DATE`.

**A link inside an organization is on two columns,** `organization_id` and the id, so a row can't point into another organization. The database refuses it.

**What goes when someone leaves** hangs on their membership, so the database deletes it by itself: `voice_samples`, `notes`, `messages`, `agent_actions` and `connections` have a foreign key on `(organization_id, user_id)` to `memberships`, with `ON DELETE CASCADE`.

```mermaid
erDiagram
    direction LR
    organizations ||--o{ memberships : has
    users ||--o{ memberships : has
    organizations ||--o{ features : has
    features ||--o{ updates : groups
    users ||--o{ updates : sends
    users ||--o{ posts : writes
    posts ||--|{ post_versions : keeps
    posts ||--o{ post_updates : uses
    updates ||--o{ post_updates : "used in"
    posts ||--o{ comments : has
    launches ||--o{ launch_people : has
    launch_people |o--o| posts : "is told in"
    users ||--o{ messages : chats
    users ||--o{ notes : keeps
```

## People and sign-in

| Table                   | Columns                                                                                                                                                                  | Worth knowing                                                                                                                 |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| `users`                 | `email` unique, lower case. `name`. `time_zone`                                                                                                                          | One person can be in several organizations                                                                                    |
| `login_links`           | `email`, `token_hash` null, unique, `expires_at` null, `used_at` null                                                                                                    | Works once, for 15 minutes. The job that sends it fills in the hash and the end. Deleted after a day                          |
| `sessions`              | `user_id`, `token_hash` unique, `expires_at`, `last_used_at`                                                                                                             | 30 days                                                                                                                       |
| `organizations`         | `name`, `time_zone`, `writing_rules`, `private_words TEXT[]`, `colour` null, `logo_media_id` null, `embedding_average VECTOR` null, `embedding_count`                    | `private_words` are customer names and the like that must never be in a post                                                  |
| `memberships` **org**   | `user_id`, `role`, `team_id` null, `job_title`, `about`, `banned_words TEXT[]`, `writes_posts`, `chat_summary`, `chat_summary_until`, `chat_opened_at`, `bell_opened_at` | Unique on organization and user. `role`: `member`, `lead`, `admin`, `owner`. `writes_posts` off means the agent plans nothing |
| `teams` **org**         | `name`                                                                                                                                                                   | Optional. Only for filtering people, never for hiding things                                                                  |
| `invites` **org**       | `email`, `role`, `team_id` null, `invited_by`, `token_hash` null, unique, `expires_at` null, `accepted_at` null                                                          | 7 days from when it is sent                                                                                                   |
| `voice_samples` **org** | `user_id`, `text`                                                                                                                                                        | Private to the person. One row for each, so one can be changed alone                                                          |

## Coding agents

| Table                  | Columns                                                                                                                                                       | Worth knowing                                                                                     |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `connections` **org**  | `user_id`, `name`, `client_id` null, `key_hash` null, `last_used_at`, `removed_at`                                                                            | One row for each coding agent. A personal key sets `key_hash`, a browser sign-in sets `client_id` |
| `oauth_clients`        | `client_id` unique, `name`, `redirect_uris TEXT[]`, `fetched_at`                                                                                              | Not tied to an organization                                                                       |
| `oauth_requests`       | `id_hash` unique, `client_id`, `redirect_uri`, `redirect_uri_given`, `state` null, `code_challenge`, `resource`, `expires_at`, `used_at` null                 | What waits for Allow, for 10 minutes. The id is in an address, so only its hash is kept           |
| `oauth_codes` **org**  | `code_hash` unique, `connection_id`, `client_id`, `user_id`, `redirect_uri`, `redirect_uri_given`, `code_challenge`, `resource`, `expires_at`, `used_at` null | One minute, once. Pressing Allow makes the connection and the code                                |
| `oauth_tokens` **org** | `connection_id`, `access_hash` unique, `refresh_hash` unique, `resource`, `expires_at`, `refresh_expires_at`, `replaced_at`                                   | One hour, refreshed for 90 days                                                                   |

## Work

| Table              | Columns                                                                                                                   | Worth knowing                                                                             |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `features` **org** | `name`, `name_key`, `embedding_average VECTOR` null, `embedding_count`                                                    | Unique on organization and `name_key`, which is the name in lower case with single spaces |
| `embedding_model`  | `name`                                                                                                                    | One row: which model made every vector in this database                                   |
| `updates` **org**  | `user_id`, `connection_id` null, `feature_id`, `headline`, `detail`, `embedding VECTOR` null, `search TSVECTOR` generated | Can be deleted by its sender, never edited                                                |

## Posts

| Table                       | Columns                                                                                                                                                                                                                                                                         | Worth knowing                                                                                                                                                                                                                                               |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `posts` **org**             | `user_id`, `feature_id` null, `launch_id` null, `topic`, `angle`, `day` null, `day_reason`, `state`, `question` null, `asked_at` null, `version_id` null, `edited_at` null, `posted_at` null, `posted_text` null, `deleted_at` null, `embedding VECTOR` null, `search TSVECTOR` | `state`: `planned`, `question`, `ready`, `posted`. `edited_at` is the last time the person changed anything by hand                                                                                                                                         |
| `post_versions` **org**     | `post_id`, `number`, `text`, `media_ids UUID[]`, `made_by`, `request` null, `based_on` null                                                                                                                                                                                     | Unique on post and `number`. `made_by`: `person`, `melos`. `based_on` is the number of the version it was made from                                                                                                                                         |
| `post_events` **org**       | `post_id`, `user_id` null, `kind`, `detail JSONB`                                                                                                                                                                                                                               | What isn't text: `planned`, `moved`, `copied`, `posted`, `not_posted`, `deleted`, `recovered`, `comment_done`. `detail` holds the number of the version it happened to, and the days of a move                                                              |
| `post_sources` **org**      | `post_id`, `url`, `title`                                                                                                                                                                                                                                                       | Web pages a post uses something from                                                                                                                                                                                                                        |
| `post_updates` **org**      | `post_id`, `update_id`                                                                                                                                                                                                                                                          | Which updates a post was written from. An update in a post that isn't deleted shows "In a post"                                                                                                                                                             |
| `comments` **org**          | `post_id`, `parent_id` null, `user_id`, `text`, `edited_at` null, `quote` null, `quote_start` null, `version_number` null, `done_at` null, `done_by` null                                                                                                                       | `parent_id` is the first comment, for a reply. Only a first comment has a quote or is done. `made_by` and `request_state` come with [20](/build/20-ask-in-comments). No `version_number` when nothing was written yet. `quote_start` counts like JavaScript |
| `comment_reactions` **org** | `comment_id`, `user_id`, `kind`                                                                                                                                                                                                                                                 | Unique on comment, user and kind. `kind`: `thumbs_up`, `heart`, `laugh`, `party`, `eyes`                                                                                                                                                                    |
| `media` **org**             | `user_id`, `kind`, `key`, `content_type`, `bytes`, `width`, `height`, `alt`, `source JSONB` null                                                                                                                                                                                | `kind`: `image`, `video`, `graphic`. `source` holds a graphic's template and words                                                                                                                                                                          |
| `launches` **org**          | `name`, `day`, `facts`, `created_by`                                                                                                                                                                                                                                            | Posts may only claim what `facts` says                                                                                                                                                                                                                      |
| `launch_people` **org**     | `launch_id`, `user_id` null, `angle` null, `post_id` null                                                                                                                                                                                                                       | Unique on launch and user. No user means the part is open again                                                                                                                                                                                             |

## The agent

| Table                   | Columns                                                                                                                                                      | Worth knowing                                                                                                                                                                                                                                                                                                                                          |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `messages` **org**      | `user_id`, `role`, `text`, `post_id` null, `reply_id` null, `send_key` null, `refused`, `steps JSONB`, `embedding VECTOR` null, `search TSVECTOR`            | `role`: `person`, `agent`. `post_id` is the post that was open. `reply_id` is the reply that answered this message. `send_key` comes from the browser and is unique for a person, so a message sent again is still there once. `steps` holds the tool calls behind a reply and what they found, for later pages. `refused` keeps a message out of them |
| `agent_actions` **org** | `user_id`, `message_id` null, `key` unique, `kind`, `target_id`, `before JSONB`, `after JSONB`, `undone_at` null                                             | What the agent did, so the chat can show it. `key` is the job and what was asked for, so a second try does nothing. No message until the reply is saved. A draft has no `after` until it is finished. The `key` of a wake starts with `wake:`, so what it did and hasn't told yet can be found                                                         |
| `notes` **org**         | `user_id`, `text`                                                                                                                                            | One short fact. Shown in Profile, where the person can change or delete it                                                                                                                                                                                                                                                                             |
| `model_calls` **org**   | `user_id` null, `purpose`, `model`, `input_tokens` null, `cached_tokens` null, `cache_write_tokens` null, `output_tokens` null, `milliseconds`, `error` null | One row for each call, so cost per person is known. `input_tokens` includes the two kinds of cached ones. `error` is one word, such as `blocked`                                                                                                                                                                                                       |

## Running

| Table  | Columns                                                                                                                                                                                                       | Worth knowing                                            |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| `jobs` | `kind`, `lane`, `organization_id` null, `user_id` null, `payload JSONB`, `state`, `run_at`, `attempts`, `held_by` null, `held_until` null, `lock_key` null, `once_key` null, `error` null, `finished_at` null | See [Jobs](/architecture/jobs). `payload` holds ids only |

## Hashes, not secrets

Sign-in links, sessions, invites, keys, codes and tokens are random 32 byte values. Only their SHA-256 is stored, so a stolen database opens nothing. A plain hash is enough because the values are random and long, unlike a password.
