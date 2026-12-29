# 13 Posts, Versions and Comments

**Goal:** the backend for writing by hand: posts with a day, versions that are never lost, and comments that stay on the right words.

## Read first

- [Posts](/architecture/posts), all of it except "When the agent edits" and "Launches"
- [Posts](/architecture/data-model#posts) in the data model, [the routes](/reference/routes#posts)

## Build

1. **Migration `0009_posts`:** `posts`, `post_versions`, `post_events`, `post_updates`, `comments`. `media_ids` stays empty until task 15, and `launch_id` comes in task 24.
2. **`posts/service.py`:** create, plan, move, save the text, restore, copied, posted, not posted, delete, bring back, history.
3. **`comments/`:** add, list, done, open again, delete.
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
- **Count the characters like LinkedIn does,** and like the frontend. Python counts code points, JavaScript's `length` counts UTF-16 units, so one emoji is 1 or 2. Find out which LinkedIn counts by pasting 3,000 emoji-heavy characters, write it in [Limits](/reference/limits), and use it on both sides.
- **`posted_text` is a copy** of what was posted. Editing afterwards doesn't change it.
- **A comment on words** is saved with the words the person saw, even if the post has changed since. Never refuse it for that.
- **Finding the quote again** is the page's work, not the database's. The backend only keeps it.
- **"Today" is in the person's time zone,** not the server's.

## Done when

By hand, with two people and `curl`:

- [ ] Type, wait, type: one version. After five minutes: two. Show the rows.
- [ ] A range of days gives all of it at once, and a range over 6 weeks is refused. Posts without a day are only in the list of all posts.
- [ ] Two saves from the same version at once: one is saved, the other gets `POST_CHANGED`.
- [ ] Restore version 1 of 3: there are four now, and the text is the first.
- [ ] Mark it posted, edit it, look at `posted_text`.
- [ ] Someone else can read and comment, and can't edit, move, delete or see the history.
- [ ] Delete and bring back, with its comments.
- [ ] A post with an emoji, Hindi, and three blank lines comes back exactly the same.
