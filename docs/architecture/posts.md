# Posts

A post belongs to one person. Their agent may plan and draft it, and from the moment they touch it, their words win.

## The states

```mermaid
stateDiagram-v2
    [*] --> planned: booked by the agent or the person
    planned --> ready: drafted, or typed by the person
    planned --> question: a fact is missing, or a check failed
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

The person's own typing decides between the first and the third: a post with text is `ready`, and one emptied again is `planned`. Editing a posted one leaves it posted, and `posted_text` keeps what went out.

A day can only be today or later, by the author's own clock. When the author moves a post, the old reason for its day goes away.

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

After any change by the agent, code runs the same checks as for a draft.

## Comments

Advice for the author. They never change the post, wake the agent or send an email.

- Anyone in the organization can comment on any post. Up to 400 characters, and up to 160 quoted from the text.
- The author presses Done on any comment. A comment is deleted only by whoever wrote it.
- One flat list. No replies, no reactions.

**Keeping a comment on the right words.** The quote, its position and the version are saved. Each time the post is shown, the page looks for the quote:

| The quote is found | The page                                                                  |
| ------------------ | ------------------------------------------------------------------------- |
| Once               | Marks it                                                                  |
| More than once     | Marks the one nearest the old position                                    |
| Not at all         | Shows the comment with its old words and "These words have changed since" |

Nothing about the comment is rewritten, so restoring an older version finds the words again.

**Asking the agent to act on one.** The agent sees the open comments of the open post, with names. "Do what Kabir said" works because the author asked. Kabir's comment alone does nothing.

## What it learns from

The draft run reads the person's last ten posts: the last version Melos made, and the version the person posted. That difference is how it learns that Riya always cuts the last line. There is no training and no score.

## Launches

A lead, admin or owner adds a launch with a name, a day and the facts. Melos suggests who should take part, from whose updates mention the feature. One model call gives each person a different angle, and each part becomes a normal post of theirs with a normal draft run.

| What happens                                        | Result                                                                 |
| --------------------------------------------------- | ---------------------------------------------------------------------- |
| Someone already has a post that day                 | The part goes on another free day that week                            |
| The facts change                                    | Parts nobody edited are written again. Authors of edited ones are told |
| Someone is left out later, or the launch is deleted | Untouched parts are deleted. Edited ones stay as normal posts          |

Whoever runs the launch can change someone's angle or day. They can't edit the text.
