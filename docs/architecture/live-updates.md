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

| Signal    | Sent to          | Refreshes                                              |
| --------- | ---------------- | ------------------------------------------------------ |
| `update`  | The organization | Updates                                                |
| `post`    | The organization | Write, Calendar, Launches, the open post               |
| `comment` | The organization | The open post, the author's bell. The id is the post's |
| `launch`  | The organization | Launches                                               |
| `member`  | The organization | People                                                 |
| `message` | The person       | Chat                                                   |
| `reply`   | The person       | The words of a reply, as they are written              |
| `note`    | The person       | Profile                                                |

Rules:

- **Signals are sent after the commit,** or a tab could read the old row. `after_commit` in `database.py` keeps them with the session, and `transaction()` sends them once it is done. A rollback throws them away.
- **A lost signal is fine.** Redis pub/sub keeps nothing. A tab that reconnects loads its page again. If Redis is down, saving still works, and the connection answers `NOT_READY` until it is back.
- **The words so far** of a running reply are kept in Redis for 10 minutes, so a second tab can catch up. The finished reply is in PostgreSQL.
- **The connection must not hold a database session.** It checks who you are, closes the session, and then streams.
- It sends a comment line every 15 seconds so proxies don't close it, and ends when the session does.

## The bell

It lists what needs this person: a new comment on their post, a reply under a comment they wrote or answered, and a question that waits for an answer. A reaction is not in it. It has no table. The list is read from open comments and posts each time, so an entry goes away when the matter is dealt with. Only `bell_opened_at` is saved, for the count.
