# 19 Drafting and Editing

**Goal:** the agent writes a first draft that sounds like the person, and changes exactly what it was asked to change.

This is what Melos is judged by. Expect to spend more time on the words in `writing.md` than on the code.

## Read first

- [The draft run](/architecture/agent#the-draft-run), [The two helpers](/architecture/agent#the-two-helpers), [When the agent edits](/architecture/posts#when-the-agent-edits)
- [Proving a change](/standards/ai#proving-a-change)

## Build

1. **`agent/checks.py`:** the five checks. Plain functions, and each gives a sentence the model can act on.
2. **`agent/readers.py`:** the fresh reader. It answers with a list of findings: the exact words, what is wrong, and which kind.
3. **`agent/drafts.py`,** the job `agent.draft`: gather, write, check, read, fix once, check, save. Its `lock_key` is `post:<post>`, so the chat goes on meanwhile.
4. **`write` and `edit`** in `agent/tools/`.
5. **Undo:** `POST O/actions/{action_id}/undo`, and the button in the chat.
6. **In the editor:** a box under the post for a change, and Shorter, Plainer and Remove for selected words. Both send a normal chat message about that post, so there is one way in.
7. **"Needs an answer"** in the list and the editor, with the question and a field. The answer goes to `POST O/posts/{post_id}/answer`, is saved as a note and starts the draft again. The question is also in [the bell](/architecture/live-updates#the-bell) until then.
8. **"Being written"** while a job for the post runs.
9. **The skills** `writing.md` and `editing.md`, for real.

## `writing.md` should teach

Start with what happened, not with a feeling about it. One idea in one post. The detail only someone who was there would know. The person's own rhythm, from their samples. No "excited", "thrilled", "game-changer", no question at the end to get comments, no list of three for its own sake, no hashtags, no emoji unless they use them. Ask rather than invent. Give credit by name to whoever did the work, unless the organization's rules say no names.

Write it from real posts that people here liked and disliked, and say in the pull request which rule came from what.

## Traps

- **The draft and a person's typing** meet all the time. The run remembers the version it started from. If the post changed, its text goes into History and doesn't become the current one.
- **`find` must be there exactly once.** Models change quotes and spaces: `'` and `’`, a normal and a narrow space. Compare without that difference, but replace in the original text.
- **Several changes at once** are all checked before the first is made. All or none.
- **History says "Went back"** when a person's version isn't based on the one right before it. Until now only Restore does that. Once a version of yours can sit in History without being current, the next one a person types looks the same, so tell the two apart then.
- **An `edit` that fails a check** is saved in History and not made current, and the agent hears why.
- **Undo after something else changed** would throw that away. Refuse with `CANNOT_UNDO`.
- **The fresh reader finds something every time,** if you let it. Tell it that "nothing" is a good answer, and look at only one round.
- **The updates are the only facts.** The fresh reader gets them and marks every claim that isn't in them. Numbers above all.
- **Private words** are matched as whole words, in any case. "Ram" must not match "program".
- **Too close to a teammate:** measure the limit like in [task 11](./11-search#measure-the-limit), with pairs people call "the same post", and write it down.

## Done when

With a real model, on ten real sets of updates from at least two people:

- [ ] Each person reads their five drafts and marks every sentence they would not say. Put the counts in the pull request. This is where we start from, and every later change is compared with it.
- [ ] No draft says something the updates don't. If one does, the fresh reader caught it.
- [ ] Updates without enough in them give a question, not a made-up post.
- [ ] A private word in an update never reaches a draft that is Ready.
- [ ] "Make the second paragraph shorter" changes only that one. Show the difference.
- [ ] Type while it writes. Your text stays, and its version is in History.
- [ ] Undo a change, then try to undo one after typing.
- [ ] Kill the worker in a draft run. It starts over and leaves one version.

::: tip Then compare
The draft run is a bet: a clean page should write better than a long chat. Ask for five of the same posts in the chat, without a run, and let the people pick without knowing which is which. Write the result in [Open Questions](/architecture/open-questions).
:::
