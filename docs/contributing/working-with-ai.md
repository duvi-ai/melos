---
description: 'How to work on the Melos code with an AI coding agent, and what to check yourself.'
---

# Working with an AI Agent

This page is for the person giving the instructions. It has the prompts we use, and what to check yourself. The rules for the agent are in [AGENTS.md](https://github.com/duvi-ai/melos/blob/main/AGENTS.md).

## One issue, one session

Give every issue a fresh session. In a long one, the agent slowly forgets what you agreed at the beginning, and the work of two issues gets tangled up. Before it writes any code, let it tell you what it understood:

```text
Read AGENTS.md, then issue #96 with `gh issue view 96`, and the pages in docs/
about the parts it touches. Tell me in a few lines what you will build, which files you will
add, and anything that is unclear or contradicts another page. Don't write code yet.
```

Read the answer carefully, because a misunderstanding is easiest to clear up now. When the plan is right, let it build:

```text
Build it. Stop and ask if you need a table, setting, route or package that the
docs don't list. When you are done, run the checks in docs/contributing/index.md, use
the change yourself, and show me the real output.
```

## What to check yourself

`npm run check` catches the mechanical mistakes, such as a file in the wrong place or a missing type. It can't catch these:

| Look for                             | Because                                                                                 |
| ------------------------------------ | --------------------------------------------------------------------------------------- |
| **"Done" without output**            | Ask for it. Better, run it yourself                                                     |
| **Something you didn't ask for**     | An extra setting, a fallback, a second way to do it. Take it out                        |
| **A swallowed error**                | `except` that returns nothing makes the problem invisible                               |
| **A check that got weaker**          | Changes to `check_structure.py`, ESLint, tests or CI that make red turn green           |
| **An invented library call**         | It looks right and doesn't exist, or did two versions ago. Ask for the link to the docs |
| **A query without its organization** | Especially a join                                                                       |
| **A changed migration**              | It must be a new one                                                                    |
| **Docs that say the old thing**      | The next person builds from them                                                        |

In the review, we may ask you about any line. If there is one you don't understand yet, work it out before you ask for the review, or ask us.

## When it gets stuck

When the same problem has defeated the agent three times, a fourth try in the same session rarely helps. Start a new one, and tell it what the error is and what has been tried. If that doesn't work either, open a draft pull request and describe where you got to. We are happy to look at something that doesn't work yet, as long as you say so.

## A second pair of eyes

Before you ask us for a review, let a new session look at it that hasn't seen any of the work:

```text
Read AGENTS.md and issue #96. Then review the changes on this
branch against them. List only real problems: what breaks, for whom, and in
which file. Don't change anything.
```

## Keep it safe

- Don't paste keys, customer names or real chats into a prompt.
- Read a command before you allow it, above all ones that delete, push or publish.
- The agent commits, pushes and opens pull requests only when you say so.
