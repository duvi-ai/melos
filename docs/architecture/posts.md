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

### Asking Melos in a comment

The author writes `@melos` in a comment or a reply, and Melos changes the post or answers. It comes with [task 20](/build/20-ask-in-comments).

**Only the author can start it.** Someone else's `@melos` does nothing. The author who agrees replies "@melos yes, do that" under it. Otherwise anyone could change a post that carries another person's name, and spend their share of the model. GitHub draws the same line: Copilot [only answers people who may change the code](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/make-changes-to-an-existing-pr).

The comment shows where it is, so nobody has to ask twice:

| State               | Means                                                                                                                                   |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| **Seen**            | Saved, and waiting for its turn                                                                                                         |
| **Working**         | A worker has it                                                                                                                         |
| **Changed**         | Melos replied with what it did, with "Undo". History shows the change. When it only answered, the reply is enough and no state is shown |
| **Needs an answer** | Melos replied with a question. The author's next reply goes on from there                                                               |
| **Couldn't do it**  | Melos replied with the reason. Writing `@melos` again tries again                                                                       |

It is a state and not a reaction, because a reaction belongs to a person and says nothing when the work fails. [Linear](https://linear.app/developers/agent-interaction) found it needs nearly the same five for the agents of others.

**It sees every open comment on the post,** with names, replies and the words they are about, so "@melos handle all of these" works. It makes one change, so one Undo takes it all back, answers under each comment it dealt with, and says under the request what is left. What it can't know, it asks. Finished comments are left out.

Melos never presses Done on the comment. The author does, after looking.

Without `@melos`, a comment is between people. The agent still sees the open comments of the open post, with names, so "do what Kabir said" in the chat works because the author asked.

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
