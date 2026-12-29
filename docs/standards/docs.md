# Writing Docs

These pages are what people and AI agents build from. A wrong page becomes wrong code.

## Rules

1. **Change the page with the code,** in the same pull request.
2. **Say each thing once.** Everywhere else, link to it. Two copies will disagree.
3. **Plain words.** Someone who learned English at school should get it the first time.
4. **Facts from outside have a link** to the official page, and to the version if it matters. Couldn't check it? Write that, and add it to [Open Questions](/architecture/open-questions).
5. **Say what is, not what will be.** Plans live in [the build plan](/build/) only.
6. **No long dashes,** and no exclamation marks.

## Which page

| It answers                              | Goes in                              |
| --------------------------------------- | ------------------------------------ |
| How do I run it?                        | Getting Started                      |
| How does it work?                       | Architecture                         |
| How must I write it?                    | Standards                            |
| What exactly are the names and numbers? | Reference                            |
| Why is it like this?                    | [Decisions](/architecture/decisions) |
| What do I build next?                   | [Build Plan](/build/)                |

A new page also needs a line in `docs/.vitepress/config.mjs`. Pages of the build plan are added by themselves.

## AGENTS.md

Three files, in the root, `backend/` and `frontend/`. They are read at the start of every session, so every line costs. Under 150 lines each, only what an agent would get wrong without it, and a link for the rest. `CLAUDE.md` only points there.

## Checking

`npm run docs` shows the site as you write. `npm run docs:build` fails on a dead link. `npm run check` checks spelling and format. A word it doesn't know but should goes into `cspell.json`.
