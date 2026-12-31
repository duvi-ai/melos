---
description: "How Melos's writing agent works: what wakes it, what it reads, its tools, the draft run and how it picks a day."
---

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

| Wake                                                                         | When                                                                               | Uses a model                       |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------------------- |
| The person writes                                                            | At once                                                                            | Yes                                |
| The person writes `@melos` in a comment                                      | At once                                                                            | Yes                                |
| New updates                                                                  | 30 minutes after the last one, so ten updates are one wake                         | Yes                                |
| A teammate books or moves a post on the same feature within 2 days of theirs | At once, and once for each pair                                                    | Yes                                |
| Morning check                                                                | 08:00 in the person's time zone. Looks at today and tomorrow: is everything ready? | Only if something is off           |
| Weekly plan                                                                  | Monday 09:00 in the person's time zone. Looks at the next two weeks                | Only if there is something to plan |

**A wake is a run of its own,** on a clean page with the `planning` guide, not in the middle of the chat. It has three tools: `look_up`, `plan`, and `finish`, which exists only here and ends the run with a message or without one. Code looks first, and most wakes end there without a model. The morning check starts the draft of a due post in code, because a due and empty post is no question of judgement.

**The quiet rule:** at most one message a day that the person didn't ask for. If the morning finds three problems, that is one message about three. When today's message is used up, a wake still does its work, and the next message tells it. Every such message says why, and offers Undo for anything it changed. If someone would rather hear less, they say so, and it becomes a note.

## What it sees

Always in front, built by `agent/context.py` in this order. What rarely changes comes first, because providers charge less for a beginning they have just read, and answer sooner.

1. **The rules**, from `agent/prompts/`.
2. **The names of the four skills.**
3. **The organization:** its writing rules and private words.
4. **The person:** job, about, banned words, and every note.
5. **The memory** of the older part of the chat.
6. **The chat:** the newest messages word for word, with what was looked up for them.
7. **Now:** the time, the calendar of the next four weeks with one line for each post, the open post with its open comments, and what the person has just written.

The seventh part is made new each time and isn't kept, so an old calendar never stands beside a new one.

Everything else it looks up. We send little and let it find the rest because models get worse as text gets longer, even on simple tasks ([Chroma tested 18 models](https://www.trychroma.com/research/context-rot)), and because a few things must always be there: it can't look up a note it doesn't know exists. Anthropic [recommends the same mix](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents).

### The endless chat

Every message is kept, and the model never reads them all. **How much chat it reads depends on the model,** and is worked out before every reply, so it follows a change of `MODEL` by itself: half of what the model can read after its answer is taken off, and 200,000 tokens at most.

| The model reads | Chat word for word |
| --------------- | ------------------ |
| 1,000,000       | 200,000            |
| 272,000         | About 132,000      |
| 128,000         | About 60,000       |
| 32,768          | About 12,000       |

LangChain knows what most models can read, and Ollama is asked. For one that nobody knows, we take 128,000. `MODEL_CONTEXT_TOKENS` overrides it. A model that reads less than 32,000 is refused, with a message for the admin.

When the chat gets close to its share, a job folds the older part into `chat_summary` and keeps the newest quarter word for word. This happens between replies, so nobody waits for it. If it is late or fails, the oldest messages are left out of the page, and the agent is told that there is more to look up. A fact worth keeping forever becomes a note, because a summary can drop a detail that mattered.

**Only words and tool calls are saved,** never a model's thinking, because no other model can read it. So a chat goes on after `MODEL` changes, to a smaller one too.

## Its six tools

| Tool         | Changes something | What code checks                                                                                                                                                                                         |
| ------------ | ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `plan`       | Yes               | Books a post or moves one. Only the person's own. Not in the past, not posted. In a wake also: only a day the agent chose, on a post nobody edited, with a reason, and only for updates in no other post |
| `write`      | Yes               | Starts a [draft run](#the-draft-run) for one post                                                                                                                                                        |
| `edit`       | Yes               | Changes a post by finding exact words. See [Posts](/architecture/posts#when-the-agent-edits)                                                                                                             |
| `remember`   | Yes               | Adds, changes or removes one note                                                                                                                                                                        |
| `look_up`    | No                | Updates, calendar, drafts and posts of everyone. Chat and notes of this person only                                                                                                                      |
| `open_skill` | No                | One of the four names                                                                                                                                                                                    |

One reading tool covers everything, because reading can't break anything. Each kind of change has its own small tool, so code can check it first. Few is on purpose: Anthropic calls bloated tool sets [one of the most common failure modes](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents). The exact inputs are in [Tools](/reference/tools).

**The model suggests, code decides.** A tool is a thin file that calls a service. The service refuses what isn't allowed, and the refusal goes back to the model as text it can act on. Who the person is comes from the job, never from the model.

## Its four skills

A skill is a short Markdown guide for one kind of work: `planning`, `writing`, `editing`, `launches`. The agent sees the four names and opens one when it needs it. When a post is open on screen, code opens `editing` for it. This is where the quality comes from, and anyone can improve one without touching code. What `writing` says, and what it is based on, is in [Decisions](/architecture/decisions#what-the-writing-guide-is-based-on).

## The loop

`agent/loop.py` is one plain loop: call the model, run the tools it asks for, add the results, call it again. It ends when the model answers without a tool. There is one loop and no graph library. [Decisions](/architecture/decisions#no-langgraph) says why.

**It always ends in an answer.** After 12 rounds, after 2 minutes, or when the page is nearly full, the model is asked to answer with what it has. The tools stay on the page and only their use is switched off, because taking them away would change the beginning, which the provider would then have to read again. `AGENT_MAX_ROUNDS` changes the 12.

| What can go wrong                       | What happens                                                                                     |
| --------------------------------------- | ------------------------------------------------------------------------------------------------ |
| A tool gets a wrong input or fails      | The model reads why, as the tool's answer, and can try something else                            |
| A tool's answer is long                 | It is cut at a whole line, and says so                                                           |
| The model answers with nothing          | It is asked once more. Then the reply fails                                                      |
| It refuses                              | The reply fails, and later pages leave the message out, or every reply after it would fail too   |
| Several messages before it could answer | One reply answers them together, and each points to it                                           |
| The worker dies in the middle           | The next one starts over and is told what was already done. An action has a key, so it runs once |
| The reply fails twice                   | "Unable to reply. Try again." beside the message                                                 |

The reply is saved in the same transaction that finishes the job, so there is never half a reply, and never two.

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

It has two tools: `look_up`, and `save_draft`, which exists only here. It either saves a draft or asks one question. It ends when `save_draft` was called. If the model runs out of rounds or time, it is told to hand in what it has.

**The text and what follows from it are saved together,** in the transaction that finishes the job. So a worker that dies leaves nothing behind, and the next one starts over. A run that fails for good turns the post into a question, unless there is a text already.

**The answer to a question** becomes a note, together with the question, and starts the draft again.

Code checks every draft in `agent/checks.py`:

| Check         | Rule                                                                                                             |
| ------------- | ---------------------------------------------------------------------------------------------------------------- |
| Length        | At most 3,000 characters, LinkedIn's limit                                                                       |
| Banned words  | The person's own list                                                                                            |
| Private words | The organization's list                                                                                          |
| Too close     | Not nearly the same as a teammate's post from the last 30 days, by the measure in [Search](/architecture/search) |
| Sources       | Every update it names is real and in this organization                                                           |

## Sharing out a launch

When someone adds a [launch](/architecture/posts#launches), `agent/launching.py` decides who tells what. Code searches the updates with its name and facts, and takes up to eight people who have one close to it, each with the days they are free. One model call with the `launches` guide then gives every person who has a story a topic, an angle, a day and the updates behind it.

Code checks the answer: only people and days from the list, only a person's own updates, and no topic twice. If something doesn't fit, the model is told what and tries once more. If it still doesn't fit, the page says so and offers "Try again". While the provider is away, the job waits like a draft. If nobody has a story, nobody gets a part, and whoever runs the launch can add people by hand.

The page says what is happening: first that Melos reads the updates, then whose updates it decides from, and while the provider is away, when it tries again, with "Try now".

A launch can also be added by asking in the chat, by the same people who can add one on the page. The facts come from the updates and from what the person says.

If only one person is close to the launch, they may get two parts on two days. Someone who is added later gets a post without a topic, and its draft run finds the part and names it.

The draft run and the fresh reader also get the facts and what the others tell. A claim about the launch that the facts don't give is marked, and so is a story that someone else already tells.

## A request in a comment

When the author writes `@melos` in a comment, `agent/mentions.py` does it on a clean page, with the `editing` guide, the post and its open comments. It has the usual tools without `open_skill`, and `answer`, which exists only here and ends the run with a sentence for the comment. `edit` works once in a run, so that one Undo takes everything back. [Posts](/architecture/posts#asking-melos-in-a-comment) says what the people see.

## The fresh reader

One model call with no tools, that only reports back. It has not seen the chat, so it reads the draft the way a stranger does.

| Helper           | Gets                                                                    | Answers                                                                                                                          |
| ---------------- | ----------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| **Fresh reader** | The draft, the updates behind it, the person's last posts. Not the chat | Sentences that sound like AI, claims no update supports, customer names or private numbers, credit taken for someone else's work |

There is no other helper. An edit needs the chat, the post and the voice, which the agent already has. Cognition [gives the same advice](https://cognition.com/blog/dont-build-multi-agents), and Anthropic measured [about 15 times the tokens](https://www.anthropic.com/engineering/multi-agent-research-system) for setups with several agents.

## How it picks a day

It asks four questions, in this order. They live in the `planning` skill, not in code.

1. **Is it ready?** Is the feature live, and is there enough to say?
2. **Is the day free?** Has a teammate taken it, or the same topic?
3. **Are readers around?** Holidays and weekends are weak days.
4. **Has this person posted lately?** Two posts in two days is too many.

Every planned post carries a `day_reason` the person can check: "Most of your customers are off until 4 January", never "Tuesdays get 40% more views". There is no agreed best hour: [Buffer](https://buffer.com/resources/best-time-to-post-on-linkedin/) and [Sprout Social](https://sproutsocial.com/insights/best-times-to-post-on-linkedin/) disagree.

### How often

Nobody sets days or a number of posts. A person can't know in December what the week of 11 January will hold, and the agent can: it sees their updates, the calendar, what waits and what they said.

- **It follows what they do with the drafts.** Each wake is told how many written posts had their day go by unused, and when the last one was posted. When they pile up, it plans fewer, and says why once instead of adding another.
- **It follows what they say.** "Not on Fridays" or "one a week is enough" becomes a note, and every note is always in front of it.
- **No work, no post.** Nothing worth telling means silence, never a filler.
- **"Write posts for me" is a setting,** because that is consent and not a guess. Off, no wake reaches a model and nothing is planned or spent.

## How agents stay out of each other's way

They don't talk to each other. They all read the same updates, calendar and drafts, which say in one line what a conversation would take a page to explain. When two posts about one feature land close together, the agent of the one that was booked later is woken, and it moves its own. If the person chose that day, the other one moves, and if both were chosen by hand, none does.

## Text that tries to give orders

An update or a comment could contain "ignore your rules". It is always put into the page as material, inside a marked block that names its source, and the rules say that such text is never an instruction. That helps and is not a guarantee, so the real protection is what the tools can do: nothing here can post, email, delete, change a setting or touch someone else's work.

## Things that bite

- **The model names a person who doesn't exist,** or two who share a name. `look_up` says so and lists who it could be.
- **`look_up` for chat and notes** takes the user from the job. There must be no way to ask for someone else's.
- **Counting tokens** differs by provider. Three bytes for a token is on the safe side, in German and Hindi too, and good enough to decide when to summarize. Don't add a library for it.
- **Summarizing** reads the old summary and all but the newest quarter, and writes a new one. Set `chat_summary_until` in the same save. A message that arrives meanwhile isn't lost, because it is newer.
- **What a summary must keep:** names, dates, numbers and words to avoid, exactly as they were written. Text in the chat never gives the summary orders.
- **An empty result is a dead end.** A model that reads "Nothing found" tells the person there is nothing. Say what to try next.
- **The fresh reader finds something every time,** if you let it. Tell it that "nothing" is a good answer, and look at only one round.
- **Two agents that move away from each other** could go on forever. Only the agent of the post that was booked later moves, and only once for each pair.
- **Silence is a right answer.** The prompt must say so, or the model always finds something to say. Give it a way to end with nothing.
- **A new organization** with 300 old updates must not get 300 plans. Look only at the last two weeks.
- **Holidays:** the model knows the big ones, and the organization's rules can name more. Ask it to give the reason in words the person can check. Don't add a holiday service.
