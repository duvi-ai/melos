# 13 Posts, Versions and Comments

**Goal:** the backend for writing by hand: posts with a day, versions that are never lost, and comments that stay on the right words.

## Read first

- [Posts](/architecture/posts), all of it except "When the agent edits" and "Launches"
- [Posts](/architecture/data-model#posts) in the data model, [the routes](/reference/routes#posts)

## Build

1. **Migration `0009_posts`:** `posts`, `post_versions`, `post_events`, `post_updates`, `comments`, `comment_reactions`. `media_ids` stays empty until task 15, and `launch_id` comes in task 25.
2. **`posts/service.py`:** create, plan, move, save the text, restore, copied, posted, not posted, delete, bring back, history.
3. **`comments/`:** add, reply, change, react, list, done, open again, delete.
4. **The routes** under "Posts", except media.
5. **Signals** `post` and `comment`.
6. **`posts.search`** is filled by the service each time a version becomes the current one, and the job from task 11 then makes `posts.embedding`.
7. **`feature_id`** is the feature most of the post's updates belong to. Without updates it is empty.
8. **Leaving:** `organizations/` calls `posts/`. Posts that aren't posted are deleted, posted ones stay.

## Saving the text

```mermaid
flowchart TD
    A[PUT text, based_on] --> B[Lock the post's row]
    B --> C{based_on is<br>the current version?}
    C -->|no| D[409 POST_CHANGED]
    C -->|yes| E{Same person, under 5 minutes,<br>nothing else happened?}
    E -->|yes| F[Update that version]
    E -->|no| G[Add a version,<br>make it current]
```

## Traps

- **Lock the post's row before you compare.** Otherwise two tabs both find the right version and one save is lost.
- **When a version is updated in place,** its id stays, so `based_on` can't see a second tab in the same sitting. Send the version's `updated_at` along with its id, and compare both.
- **Don't trim or tidy the text.** Line breaks are how people write on LinkedIn. `Body` trims by default, so turn it off for this field.
- **Count the characters like the frontend does.** Python counts code points, JavaScript's `length` counts UTF-16 units, so one emoji is 1 or 2. We take the stricter way, on both sides. [Limits](/reference/limits) says why.
- **`posted_text` is a copy** of what was posted. Editing afterwards doesn't change it.
- **A comment on words** is saved with the words the person saw, even if the post has changed since. Never refuse it for that.
- **Finding the quote again** is the page's work, not the database's. The backend only keeps it.
- **"Today" is in the person's time zone,** not the server's.

## Done when

By hand, with two people and `curl`:

- [x] Type, wait, type: one version. After five minutes: two. Show the rows.
- [x] A range of days gives all of it at once, and a range over 6 weeks is refused. Posts without a day are only in the list of all posts.
- [x] Two saves from the same version at once: one is saved, the other gets `POST_CHANGED`.
- [x] Restore version 1 of 3: there are four now, and the text is the first.
- [x] Mark it posted, edit it, look at `posted_text`.
- [x] Someone else can read and comment, and can't edit, move, delete or see the history.
- [x] A reply to a reply lands under the first comment. A reply to a finished comment opens it again.
- [x] Twelve presses on the same reaction at once count as one.
- [x] Done, two replies and a reaction at the same moment, 25 times: no error and no reply lost. Deleting a comment while someone replies: the reply is refused or goes with it.
- [x] Delete and bring back, with its comments.
- [x] A post with an emoji, Hindi, and three blank lines comes back exactly the same.

## What we found

- **"Has anything happened since?" by the clock is wrong.** A request that waited for the lock carries the time it started, so a copy could look older than the save before it. Events now name the version they happened to.
- **`posts/` can't ask `organizations/` or `updates/`,** because both lead back to it. [Structure](/standards/structure#who-may-call-whom) says how it gets what it needs.
- **`post_updates` has no route yet.** The agent fills it from [task 21](./21-planning) on, through `posts.create`.
- **Speed,** on a laptop with 200 people and 10,000 posts of 8 versions each: a week with 300 posts takes 10 ms, a save while typing 9 ms, a search 35 ms. A page of 25 comments with 500 replies and their reactions takes 20 ms.
