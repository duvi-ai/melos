# Working with an AI Agent

Most of Melos will be written with one, so the repo is set up for it. This page is for the person giving the orders. The agent's own rules are in [AGENTS.md](https://github.com/duvi-ai/melos/blob/main/AGENTS.md).

## One task, one session

Start a fresh session for each task. Long ones forget the beginning, and work from two tasks gets mixed up.

```text
Read AGENTS.md, then docs/build/06-updates.md and everything it lists under
"Read first". Tell me in a few lines what you will build, which files you will
add, and anything that is unclear or contradicts another page. Don't write code yet.
```

Read the answer. It is the cheapest moment to find a misunderstanding. Then:

```text
Build it. Stop and ask if you need a table, setting, route or package that the
docs don't list. When you are done, run everything under "Done when" and show me
the real output.
```

## What to check yourself

The checks in `npm run check` catch a wrong place, a comment, a missing type. They can't catch these:

| Look for                             | Because                                                                                 |
| ------------------------------------ | --------------------------------------------------------------------------------------- |
| **"Done" without output**            | Ask for it. Better, run it yourself                                                     |
| **Something you didn't ask for**     | An extra setting, a fallback, a second way to do it. Take it out                        |
| **A swallowed error**                | `except` that returns nothing makes the problem invisible                               |
| **A check that got weaker**          | Changes to `check_structure.py`, ESLint, tests or CI that make red turn green           |
| **An invented library call**         | It looks right and doesn't exist, or did two versions ago. Ask for the link to the docs |
| **A query without its organization** | Especially a join                                                                       |
| **A changed migration**              | It must be a new one                                                                    |
| **Docs that say the old thing**      |                                                                                         |

You must be able to explain every line in the review. If you can't, ask the agent until you can, or ask us.

## When it gets stuck

If the third try at the same problem fails, stop. Start a fresh session with the error and what was tried. If it still fails, open a draft pull request with what you know. An honest "this doesn't work yet" is welcome.

## A second pair of eyes

Before asking for a review, open a new session that hasn't seen the work:

```text
Read AGENTS.md and docs/build/06-updates.md. Then review the changes on this
branch against them. List only real problems: what breaks, for whom, and in
which file. Don't change anything.
```

## Keep it safe

- Don't paste keys, customer names or real chats into a prompt.
- Read a command before you allow it, above all ones that delete, push or publish.
- The agent commits, pushes and opens pull requests only when you say so.
