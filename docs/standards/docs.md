---
description: 'How to write and keep the Melos docs true.'
---

# Writing Docs

These pages are what people and AI agents build from. A wrong page becomes wrong code.

## Rules

1. **Change the page with the code,** in the same pull request.
2. **Say each thing once.** Everywhere else, link to it. Two copies will disagree.
3. **Plain words, in whole sentences that lead to each other.** Someone who learned English at school should enjoy reading it. Say what something is before you explain it, and why before how. Name a heading after what is under it, so that people can find it. Use an example when it helps to understand something, and keep lists and tables for things people look up.
4. **Facts from outside have a link** to the official page, and to the version if it matters. Couldn't check it? Write that.
5. **Say what is, not what will be.** Plans live in [issues](https://github.com/duvi-ai/melos/issues) only.
6. **No long dashes,** and no exclamation marks.

## Which page

| It answers                              | Goes in                                                        |
| --------------------------------------- | -------------------------------------------------------------- |
| How do I use it?                        | Guide                                                          |
| How do I run it for my team?            | Self-hosting                                                   |
| How do I change it?                     | Contributing                                                   |
| How does it work?                       | Architecture                                                   |
| How must I write it?                    | Standards                                                      |
| What exactly are the names and numbers? | Reference                                                      |
| Why is it like this?                    | [Decisions](/architecture/decisions)                           |
| What comes next?                        | An issue, and one line in the [roadmap](/contributing/roadmap) |

A new page also needs a line in `docs/.vitepress/config.mjs`, and a `description` at its top. Search engines and shared links show it.

## AGENTS.md

Three files, in the root, `backend/` and `frontend/`. They are read at the start of every session, so every line costs. Under 150 lines each, only what an agent would get wrong without it, and a link for the rest. `CLAUDE.md` only points there.

## Checking

`npm run docs` shows the site as you write. `npm run docs:build` fails on a dead link. `npm run check` checks spelling and format. A word it doesn't know but should goes into `cspell.json`.
