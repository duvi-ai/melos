---
description: 'How open pages in Melos change by themselves, with server-sent events and Redis.'
---

# Live Updates

An open page changes by itself when something is saved. Each tab keeps one connection to the backend with server-sent events.

```mermaid
sequenceDiagram
    participant W as Worker or API
    participant R as Redis
    participant B as Backend
    participant T as Open tab
    W->>W: Saves and commits
    W->>R: "post 123 changed"
    R->>B: Passes it on
    B->>T: event: post, data: {"id": "123"}
    T->>B: GET post 123
    B-->>T: The post, after the usual permission check
```

**A signal carries only a kind and an id, never content.** Permission is therefore checked on the normal request, and a signal can't leak anything. The one exception is a chat reply while it is being written, sent word by word to the one person reading it.

| Signal         | Sent to          | Refreshes                                              |
| -------------- | ---------------- | ------------------------------------------------------ |
| `update`       | The organization | Updates                                                |
| `post`         | The organization | Write, Calendar, Launches, the open post               |
| `comment`      | The organization | The open post, the author's bell. The id is the post's |
| `launch`       | The organization | Launches                                               |
| `member`       | The organization | People, also when someone's agents change              |
| `message`      | The person       | Chat                                                   |
| `reply`        | The person       | The words of a reply and its thinking, as they come    |
| `note`         | The person       | Profile                                                |
| `profile`      | The person       | Profile, the name in the sidebar                       |
| `organization` | The organization | People, Settings, the name in the sidebar              |

Rules:

- **Signals are sent after the commit,** or a tab could read the old row. `after_commit` in `database.py` keeps them with the session, and `transaction()` sends them once it is done. A rollback throws them away.
- **A lost signal is fine.** Redis pub/sub keeps nothing. A tab that reconnects loads its page again. So does a page that the browser's Back brings back, if a signal came in while it was not on screen. If Redis is down, saving still works, and the connection answers `NOT_READY` until it is back.
- **The words so far** of a running reply are kept in Redis for 10 minutes, so a second tab can catch up. Each piece has a number that only grows: a tab that misses one asks for the words so far, and drops what it already has. A piece with `clear` starts over. The finished reply is in PostgreSQL.
- **Words are sent ten times a second at most.** If Redis is away, the reply is still written, and shows up whole.
- **The connection must not hold a database session.** It checks who you are, closes the session, and then streams.
- It sends a comment line every 15 seconds so proxies don't close it, and ends when the session does.

## The bell

It lists what waits for this person: a comment on their post, and a reply under a comment they wrote or answered. A reaction is not in it. A question Melos has about one of their posts is in it too, until it is answered, and so is what Melos replied to an `@melos`.

- **One entry for each open comment,** with the last thing said under it, newest first. It is there while someone else had the last word.
- **It goes away by itself** when they answer, when the comment is done, or when the post is deleted. So there is nothing to mark as read or to clear.
- **Opening the bell clears the count.** What is new since the last time keeps a dot while the list is open. Only `bell_opened_at` is saved for this, set by the database's own clock, because it is compared with `created_at`.
- **It has no table.** The list is read from comments and posts each time. A question has its own `asked_at`, so moving the post doesn't make it new again. A table would hold a second copy that every reply, "Done" and deletion has to keep right, and it earns that only when each entry has a read mark or can be put off, as in Outline and Plane. Measured with 252,000 comments: 9 ms for someone with 2,000 posts and 1,100 entries. An index on who wrote a comment changed nothing, so there is none.
- **Pressing an entry** opens the post with `comment=<id>` in the address. The Write page loads older comments until it finds that one, shows it, and takes the parameter out again.

## Things that bite

- **The connection must not hold a database connection for hours.** With `yield` in the route itself, a dependency with `scope="function"` may stay open until the stream ends. Check the member in a normal transaction that closes first, and prove it with the count below.
- **FastAPI's `EventSourceResponse` already sends a ping every 15 seconds** and turns off buffering in nginx. Don't write your own.
- **People lose access while connected.** Check the membership again every minute, and close the stream if it is gone.
- **`EventSource` reconnects by itself,** except after some errors, when it closes for good. `openEvents` tells you through `onClosed`. Then wait, a little longer each time, and open a new one. `onOpen` runs each time it connects again: load again there.
