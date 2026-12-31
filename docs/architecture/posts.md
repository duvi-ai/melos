---
description: 'How Melos keeps posts: states, versions, two changes at once, edits by the agent, comments, and launches.'
---

# Posts

A post belongs to one person. Their agent may plan and draft it, and from the moment they touch it, their words win.

## The states

```mermaid
stateDiagram-v2
    [*] --> planned: booked by the agent or the person
    planned --> ready: drafted, or typed by the person
    planned --> question: nothing to tell without a fact, or a check failed
    question --> ready: answered or fixed by hand
    ready --> question: rewritten, and a check failed
    ready --> posted: "I've posted it"
    posted --> ready: marked by mistake
```

| `state`    | What the screen says |
| ---------- | -------------------- |
| `planned`  | Not written yet      |
| `question` | Needs an answer      |
| `ready`    | Ready                |
| `posted`   | Posted               |

**A `ready` post can have a question too.** It stands beside the text, and its answer would make the post better. It is an offer: the post can be copied and posted without it.

The person's own typing decides between the first and the third: a post with text is `ready`, and one emptied again is `planned`. Editing a posted one leaves it posted, and `posted_text` keeps what went out.

A day can only be today or later, by the author's own clock. When the author moves a post, the old reason for its day goes away. A day with a reason was chosen by their agent, which may move it again. A day without one was chosen by a person and stays.

A deleted post has `deleted_at` set and keeps its state, so bringing it back returns it to where it was. "Being written" is not a state. It is shown while a job for that post is running, so a crashed worker can't leave a post stuck.

## Versions

`post_versions` only grows. A version holds the full text, the media, who made it, and what was asked. `posts.version_id` points at the current one.

- **Typing** saves shortly after a pause. Saves by the same person less than 5 minutes apart update the same newest version, so one sitting is one line in History.
- **Restoring** an old version adds a new one with the same content, so a restore can be undone too.
- **Moves, copies and postings** are rows in `post_events`. History shows both, in order.

::: info The one exception to "only ever added"
The newest version may be updated while its author is still in the same sitting. Once five minutes pass, or anything else happens to the post, it is closed. Every event says which version it happened to, so an event on the newest version closes it, without comparing clocks.
:::

## When two changes meet

Every save says which version it started from: its id, and when it was last saved, because a version that is still open changes without getting a new id. A save with the text that is already there always works, so a page can safely send the same one twice.

| Who saves  | The post has not changed | The post has changed                                                                                                                    |
| ---------- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| The person | Saved                    | Refused with `POST_CHANGED`. The page loads the current version and shows both, so nothing is lost                                      |
| The agent  | Saved and made current   | Saved as a version, not made current. The agent says: "You changed this while I was working, so I left yours alone. Mine is in History" |

## When the agent edits

It never sends the whole post back. It sends the exact words to find and the words to put there:

```json
{
  "post_id": "...",
  "changes": [
    {
      "find": "We're excited to see how teams use it!",
      "replace": "And if nobody is free, it says so. That beats hold music."
    }
  ]
}
```

`find` must be in the post exactly once. Otherwise the change is refused with the reason, and the model tries again. It can't quietly alter a paragraph, because it never sends one. OpenAI's Canvas [works on a similar idea](https://openai.com/index/introducing-canvas/).

A rewrite of the whole post is a draft run, and happens only when the person asks for one.

Quotes and spaces are compared without their differences, because models change `’` to `'`, but the text around them stays as it was.

After any change by the agent, code runs the same checks as for a draft. Only what the change made worse counts. A change that fails is kept in History as "Tried: ...", isn't made current, and the agent hears why.

**Undo** stands under the reply in the chat. It works while the post still has the text that change left behind. After that it is refused with `CANNOT_UNDO`, because it would throw away something newer.

## Comments

Advice for the author. A comment never changes the post by itself, and never sends an email.

- Anyone in the organization can comment on any post, reply, and react. Up to 400 characters, and up to 160 quoted from the text.
- **Replies are one level deep,** at most 100 under one comment. A reply to a reply lands under the same comment. Google Docs and [Notion](https://www.notion.com/help/comments-mentions-and-reminders) do the same, because a tree of answers is hard to read beside a text.
- **The author presses Done,** on the first comment and so on everything under it. It folds away and can be opened again. A reply opens it again too, because then the matter isn't finished.
- **Reactions** are 👍 ❤️ 😄 🎉 👀, each once for one person. They are for "yes" and "thanks", which would open a finished comment as a reply. Five that everyone reads the same way, instead of [all of them](https://linear.app/docs/comment-on-issues).
- People change and delete only what they wrote themselves. A changed comment says "Edited". Deleting the first comment takes its replies with it, so the page asks and says how many.

**Keeping a comment on the right words.** The quote, its position and the version are saved. Each time the post is shown, the page looks for the quote:

| The quote is found | The page                                                                  |
| ------------------ | ------------------------------------------------------------------------- |
| Once               | Marks it                                                                  |
| More than once     | Marks the one nearest the old position                                    |
| Not at all         | Shows the comment with its old words and "These words have changed since" |

Nothing about the comment is rewritten, so restoring an older version finds the words again.

A comment is between people, until the author writes `@melos` in one. The agent also sees the open comments of the open post, with names, so "do what Kabir said" in the chat works because the author asked.

### Asking Melos in a comment

The author writes `@melos` and what they want, and the answer comes as a reply in the same place. Only the author's words start anything. When a colleague writes `@melos`, it is an ordinary comment, and the author can answer "@melos yes, do that".

| `request_state` | On the comment    | The words behind the emoji |
| --------------- | ----------------- | -------------------------- |
| `seen`          | 👀                | Seen by Melos              |
| `working`       | 👀                | Melos is working on it     |
| `changed`       | ✅                | Changed by Melos           |
| `answered`      | Nothing more      |                            |
| `question`      | Needs your answer |                            |
| `failed`        | Couldn't do it    |                            |

Melos reacts the way a teammate would. The words show on hover and are read out by a screen reader. A question and a failure stay in words, because the author has to do something.

- **The comment and its job are saved together,** so 👀 is never an empty promise.
- **After a question, the author just answers.** Their next reply under that comment goes on without a second `@melos`.
- **One request makes one change,** and one Undo takes all of it back. "@melos handle all of these" changes the post once and leaves a sentence under each comment it dealt with.
- **It can read a page you link,** such as "@melos correct the date, see https://...". [It doesn't search](/architecture/agent#reading-the-web), because everyone reads the answer.
- **It works on a clean page without the private chat,** because everyone reads its replies. A `look_up` of the chat is refused in code, and the rules tell it to keep the person's notes to itself.
- **Several requests of one person** are done one after another, in the same line as their chat, so two changes never meet.
- **A worker that dies** leaves the request to the next one. If the post was already changed by then, the reply says so and nothing is changed twice.

## Launches

A launch is one announcement that several people tell, each from their own side. A lead, an admin or the owner gives it a name, a day and the facts, which is everything that is true about it. Melos looks for the people whose updates are close to it and gives each of them a different part. [The agent](/architecture/agent#sharing-out-a-launch) says how.

**A part is a normal post** with a `launch_id`. It belongs to its author like any other, shows up in Write and Calendar, and gets a normal draft run that also reads the facts. There is no second table for the people, because the posts already say who takes part, what they tell and when.

| What happens                                  | A post its author never edited   | A post its author edited                   |
| --------------------------------------------- | -------------------------------- | ------------------------------------------ |
| The name or the facts change                  | Written again                    | Left alone, and the author is told         |
| Someone's part changes                        | Written again                    | Gets the new topic. The text is left alone |
| The launch moves                              | Moves along                      | Moves along                                |
| Someone is left out, or the launch is deleted | Deleted, and can be brought back | Stays as a normal post                     |

- **"Edited"** means by hand, the same as for a day the agent wants to move. What a rewrite replaces is still in History. A posted one is never touched.
- **Whoever runs the launch changes the part and the day, never the text.** That is a right of its own, so `launches/` has its own routes for it, and the routes of a post stay with its author.
- **The posts are spread** over the day of the launch and the five working days after it. When someone already has a post on a day, they get another free one. When the launch moves, each post keeps its distance to it.
- **Each author hears about it in the chat,** in one message with fixed words. These don't count as the one unasked message of the day, because a person caused them. Their History shows who planned and moved the post.
- **Someone who leaves the organization** takes their drafts along, so their part is free again.
- **"Write posts for me" switched off** means no part either.

## What it learns from

The draft run reads the person's last ten posts: the last version Melos made, and the version the person posted. That difference is how it learns that Riya always cuts the last line. There is no training and no score.

## Things that bite

- **Lock the post's row before you compare.** Otherwise two tabs both find the right version and one save is lost.
- **Don't trim or tidy the text.** Line breaks are how people write on LinkedIn. `Body` trims by default, so turn it off for this field.
- **A comment on words** is saved with the words the person saw, even if the post has changed since. Never refuse it for that.
- **Use a plain `textarea`** that grows, with `useAutosize`. A LinkedIn post is plain text, so a rich editor adds weight and nothing else. Marks for comments show while reading, where the text is ordinary HTML, and pressing a comment leaves editing first. Never fake them with a layer behind the field. Move to [Tiptap](https://tiptap.dev) only when LinkedIn officially has bold, or when marks are needed while typing.
- **The browser's own undo** breaks as soon as code sets the value. Keep a list of texts, one for each pause, for this sitting. After that, History does it.
- **Saves must not overtake each other.** One at a time, always with the newest text. `useSaves` does that, and Copy, "I've posted it" and Delete wait in the same line. Each answer brings a new `updated_at` for `based_on`, so send it back exactly as it came: a JavaScript `Date` drops the last three digits, and the next save is refused.
- **Leaving with unsaved text:** save when the page is hidden, with `fetch(..., { keepalive: true })`. `beforeunload` doesn't run on phones.
- **A live signal about your own save** must not put the old text back while you type. Never replace text in a field that has the focus. Show a quiet note instead.
- **Copying needs a real press** in Safari. Call `navigator.clipboard.writeText` in the handler, before any `await`.
- **An input method** for Hindi or Japanese sends keys while composing. Don't save or react to Enter then. `isSendKey` shows how.
- **Several changes at once** are all checked before the first is made. All or none.
- **Private words** are matched as whole words, in any case. "Ram" must not match "program".
