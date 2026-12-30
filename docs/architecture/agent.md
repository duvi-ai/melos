# The Agent

Each person has one agent. It notices what they did, plans when to post it, writes the draft, and explains itself in the chat.

It is not a program that runs all day. It sleeps until something wakes it, works for a moment, and sleeps again. Each time it wakes, code puts together one page of text and a few tools, and a model works from that.

## What wakes it

```mermaid
flowchart LR
    M[The person writes] --> A[It always answers]
    U[Their coding agent sent an update] --> Q{Is there something<br>to do?}
    T[A teammate's change touches their post] --> Q
    C[The morning check found a problem] --> Q
    W[The weekly plan] --> Q
    Q -->|no| N[Silence]
    Q -->|yes| D[It does the work first,<br>then tells them]
```

| Wake                                                                         | When                                                                               | Uses a model             |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------------------ |
| The person writes                                                            | At once                                                                            | Yes                      |
| The person writes `@melos` in a comment on their own post                    | At once. See [Posts](/architecture/posts#asking-melos-in-a-comment)                | Yes                      |
| New updates                                                                  | 30 minutes after the last one, so ten updates are one wake                         | Yes                      |
| A teammate books or moves a post on the same feature within 2 days of theirs | At once                                                                            | Yes                      |
| Morning check                                                                | 08:00 in the person's time zone. Looks at today and tomorrow: is everything ready? | Only if something is off |
| Weekly plan                                                                  | Monday 09:00 in the person's time zone. Looks at the next two weeks                | Yes                      |

**The quiet rule:** at most one message a day that the person didn't ask for. If the morning finds three problems, that is one message about three. Every such message says why, and offers Undo for anything it changed. If someone would rather hear less, they say so, and it becomes a note.

## What it sees

Always in front, built by `agent/context.py` in this order. The parts that rarely change come first, because providers charge less for a beginning they have just read.

1. **The rules**, from `agent/prompts/`.
2. **The names of the four skills.**
3. **The organization:** its writing rules and private words.
4. **The person:** job, about, banned words, and every note.
5. **The calendar:** the next four weeks, everyone's posts, one line each.
6. **The open post,** if one is on screen, with its open comments.
7. **The chat:** the summary, then the newest messages word for word.

Everything else it looks up. We send little and let it find the rest because models get worse as text gets longer, even on simple tasks ([Chroma tested 18 models](https://www.trychroma.com/research/context-rot)), and because a few things must always be there: it can't look up a note it doesn't know exists. Anthropic [recommends the same mix](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents).

### The endless chat

Every message is kept, and the model never reads them all. When the messages after the summary pass 12,000 tokens, a job folds the older half into `chat_summary`. The newest half stays word for word. A fact worth keeping forever becomes a note, because a summary can drop a detail that mattered.

## Its ten tools

| Tool            | Changes something | What code checks                                                                                                                                       |
| --------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `plan`          | Yes               | Books a post or moves one. Only the person's own. Not in the past, not posted. A post with `edited_at` set needs the person to have asked in this turn |
| `write`         | Yes               | Starts a [draft run](#the-draft-run) for one post                                                                                                      |
| `edit`          | Yes               | Changes a post by finding exact words. See [Posts](/architecture/posts#when-the-agent-edits)                                                           |
| `remember`      | Yes               | Adds, changes or removes one note                                                                                                                      |
| `look_up`       | No                | Updates, calendar, drafts and posts of everyone. Chat and notes of this person only                                                                    |
| `open_skill`    | No                | One of the four names                                                                                                                                  |
| `search_web`    | No                |                                                                                                                                                        |
| `read_page`     | No                | Only links from a search result or typed by the person                                                                                                 |
| `make_graphic`  | Yes               | A known template, words within its limits                                                                                                              |
| `look_at_image` | No                | Only images of this organization                                                                                                                       |

One reading tool covers everything, because reading can't break anything. Each kind of change has its own small tool, so code can check it first. Ten is on purpose: Anthropic calls bloated tool sets [one of the most common failure modes](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents). The exact inputs are in [Tools](/reference/tools).

**The model suggests, code decides.** A tool is a thin file that calls a service. The service refuses what isn't allowed, and the refusal goes back to the model as text it can act on. Who the person is comes from the job, never from the model.

## Its four skills

A skill is a short Markdown guide for one kind of work: `planning`, `writing`, `editing`, `launches`. The agent sees the four names and opens one when it needs it. When a post is open on screen, code opens `editing` for it. This is where the quality comes from, and anyone can improve one without touching code.

## The loop

`agent/loop.py` is one plain loop: call the model, run the tools it asks for, add the results, call it again. It ends when the model answers without a tool, or after 12 rounds. There is one loop and no graph library. [Decisions](/architecture/decisions#no-langgraph) says why.

Reading and thinking happen with no transaction open. Each tool that changes something opens its own short one.

## The draft run

A first draft is written by the same agent on a clean page, not in the middle of a long chat.

```mermaid
flowchart TD
    B[A short brief:<br>topic, angle, day] --> W[Write]
    U[The updates behind it] --> W
    P[Notes, voice,<br>last ten posts] --> W
    S[The writing skill] --> W
    W --> C{Code checks}
    C --> F[Fresh reader]
    F -->|problems| X[Fix once] --> C2{Code checks}
    F -->|fine| R[Ready]
    C2 -->|pass| R
    C2 -->|fail| N[Needs an answer,<br>with the reason]
    W -->|a fact is missing| N
```

It has two tools: `look_up`, and `save_draft`, which exists only here. It either saves a draft or asks one question.

Code checks every draft in `agent/checks.py`:

| Check         | Rule                                                                                                             |
| ------------- | ---------------------------------------------------------------------------------------------------------------- |
| Length        | At most 3,000 characters, LinkedIn's limit                                                                       |
| Banned words  | The person's own list                                                                                            |
| Private words | The organization's list                                                                                          |
| Too close     | Not nearly the same as a teammate's post from the last 30 days, by the measure in [Search](/architecture/search) |
| Sources       | Every update it names is real and in this organization                                                           |

## The two helpers

Each is one model call with no tools, that only reports back.

| Helper           | Gets                                                                    | Answers                                                                                                                          |
| ---------------- | ----------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **Fresh reader** | The draft, the updates behind it, the person's last posts. Not the chat | Sentences that sound like AI, claims no update supports, customer names or private numbers, credit taken for someone else's work |
| **Page reader**  | One web page and one question                                           | What the page says about it, in a few lines                                                                                      |

The page reader exists because web pages are written by strangers, and some contain instructions aimed at AI. OpenAI says this is [unlikely to ever be fully solved](https://openai.com/index/hardening-atlas-against-prompt-injection/). The reader has no tools, so the worst a page can do is give a wrong answer.

There are no more helpers than these. An edit needs the chat, the post and the voice, which the agent already has. Cognition [gives the same advice](https://cognition.com/blog/dont-build-multi-agents), and Anthropic measured [about 15 times the tokens](https://www.anthropic.com/engineering/multi-agent-research-system) for setups with several agents.

## How it picks a day

It asks four questions, in this order. They live in the `planning` skill, not in code.

1. **Is it ready?** Is the feature live, and is there enough to say?
2. **Is the day free?** Has a teammate taken it, or the same topic?
3. **Are readers around?** Holidays and weekends are weak days.
4. **Has this person posted lately?** Two posts in two days is too many.

Every planned post carries a `day_reason` the person can check: "Most of your customers are off until 4 January", never "Tuesdays get 40% more views". There is no agreed best hour: [Buffer](https://buffer.com/resources/best-time-to-post-on-linkedin/) and [Sprout Social](https://sproutsocial.com/insights/best-times-to-post-on-linkedin/) disagree.

### How often

Nobody sets days or a number of posts. A person can't know in December what the week of 11 January will hold, and the agent can: it sees their updates, the calendar, what waits and what they said.

- **It follows what they do with the drafts.** Each wake is told how many drafts wait unused and when the last one was posted. When they pile up, it plans fewer, and says why once instead of adding another.
- **It follows what they say.** "Not on Fridays" or "one a week is enough" becomes a note, and every note is always in front of it.
- **No work, no post.** Nothing worth telling means silence, never a filler.
- **"Write posts for me" is a setting,** because that is consent and not a guess. Off, no wake reaches a model and nothing is planned or spent.

## How agents stay out of each other's way

They don't talk to each other. They all read the same updates, calendar and drafts, which say in one line what a conversation would take a page to explain. When two posts about one feature land close together, the later one's agent is woken, and it moves its own.

## Text that tries to give orders

An update, a comment or a web page could contain "ignore your rules". It is always put into the page as material, inside a marked block that names its source, and the rules say that such text is never an instruction. That helps and is not a guarantee, so the real protection is what the tools can do: nothing here can post, email, delete, change a setting or touch someone else's work.
