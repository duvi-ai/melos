---
description: 'Why Melos is built the way it is: each decision, its sources, and what was turned down.'
---

# Decisions

What we chose, what it was based on, and what we turned down. Sources were read in December 2026. To change one, open an issue with new evidence.

## The product

### It never posts

LinkedIn's [user agreement](https://www.linkedin.com/legal/user-agreement) bans automated access outside its official API, and people should read what goes out under their name. So: copy, paste, "I've posted it".

### Everything but chat and notes is open

Turned down: private teams, and drafts shared only by choice. Agents can only avoid repeating a teammate if they can see the teammate's drafts. Permissions would have to be repeated in search, the agent, MCP and live updates, and each place is a chance to get it wrong.

### No summaries on the Updates page

Turned down: a written summary for each feature, and a chart. A feature can take months and hundreds of updates by a dozen people. A summary of that is either vague or wrong. The feed shows the updates themselves, and [close updates](/architecture/search#close-updates) let you walk through them.

## The agent

### One agent for each person

Turned down: a planner, a writer and a chat as separate parts, and one agent for the whole company. Separate parts lose what was said on the way. A company agent would have to read everyone's private chat.

Based on: [Cognition](https://cognition.com/blog/dont-build-multi-agents) on keeping one thread, [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system) on several agents using about 15 times the tokens, and [Anthropic](https://www.anthropic.com/engineering/building-effective-agents) on starting with the simplest thing that works.

### No LangGraph

We use [LangChain](https://docs.langchain.com/oss/python/langchain/models) for one thing: the same call for every provider. [LangGraph saves the place](https://docs.langchain.com/oss/python/langgraph/persistence) of long runs so they can be resumed. Our runs last seconds, and the job queue already saves and retries. Two systems for the same thing would disagree one day.

### Edits by finding exact words

Turned down: asking for the whole post back. The most annoying thing an AI writer does is change what you didn't ask about. If it never sends the other paragraphs, it can't.

### What the writing guide is based on

`agent/skills/writing.md` decides how good a post is, so we looked at what does well before writing it, in December 2026.

| Source                                                                                                                                                                                         | What it says                                                                                                                                                                                                  |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [LinkedIn itself](https://news.linkedin.com/2026/ImprovingTheFeed)                                                                                                                             | It shows less bait for comments and less recycled text, and more real knowledge. It names no best length, day or hashtag                                                                                      |
| [180,000 posts by founders](https://megaphonestudio.com/blog/founder-story-linkedin)                                                                                                           | Stories did 1.57 times as well as usual, stories that came with news 3.74, and concrete details 1.65. A moral at the end did 0.86, and the voice of a company 0.92                                            |
| [3.26 million posts](https://b2bgrowth.eu/2026/11/03/linkedin-trends-2026/)                                                                                                                    | Under 80 words did 0.76, and a question as the first line 0.90                                                                                                                                                |
| Two public collections, each post against its author's own middle one. Our count                                                                                                               | 45 well-known people, 19,309 posts: under 40 words 0.75, 80 to 200 words 1.21, "I" 1.28, a question first 0.79. Admitting a mistake did 1.71 there, and 1.97 in 988 posts by one developer, on few posts each |
| [Berger and Milkman](https://faculty.wharton.upenn.edu/wp-content/uploads/2011/11/Virality.pdf)                                                                                                | People pass on what moves them                                                                                                                                                                                |
| [Imitating everyday writers](https://arxiv.org/html/2509.14543v1)                                                                                                                              | A few samples of someone's writing help a model a lot, and more add little                                                                                                                                    |
| [Anthropic](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) and [Google](https://ai.google.dev/gemini-api/docs/prompting-strategies) | Say what to do and why, and show a few different examples                                                                                                                                                     |

The two studies of posts come from companies that sell help with LinkedIn, and all of these numbers show what goes together, not what causes what. So the guide takes only what several of them agree on, and promises nobody a result.

**We compared it with our first version** on 36 pairs of posts from made-up updates, written by two models. Both models judged each pair in both orders without knowing which was which, 144 times in all.

| Asked                                 | New | First |
| ------------------------------------- | --- | ----- |
| Which would you read to the end?      | 124 | 20    |
| Which sounds like a person?           | 119 | 25    |
| Claims that no update supports, found | 21  | 176   |

The judges were models, and a model isn't a reader. Whether people agree is checked with real people in [two weeks of real use](https://github.com/duvi-ai/melos/issues/102).

### A draft thinks little

We wrote the same posts from made-up updates with `gemini-3.8-flash` at both levels, in January 2027.

| Thinking | One draft takes   | The posts                                                 |
| -------- | ----------------- | --------------------------------------------------------- |
| `medium` | 32 to 156 seconds | It looked up the same things again and again              |
| `low`    | 5 to 25 seconds   | As good or better, by reading them side by side ourselves |

What helped against made-up claims wasn't more thinking but a better fresh reader. It now knows the organization's name, and is told that a made-up reason hides in the sentence that says why something broke. It found 4 of 5 such claims instead of 2, and marked nothing wrongly in 15 runs, instead of 4. These are few cases, and only one model.

### A draft first, and a question beside it

Before, a missing detail stopped the draft, and people found a question where they expected a post. Now they get the post and one question beside it. Something to react to is easier than an empty page, and whoever has no time can still post.

### The provider's own web search

| Turned down                                                  | Because                                                                                                |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| Our own fetcher with a search service, as first planned      | One more key and bill for everyone who hosts it, and a page reader to keep safe                        |
| A search running all the time beside the agent's other tools | Whole pages would sit in the call that has the tools for changing things. Now only a short answer does |
| A button or a setting                                        | Whether a question needs the web is easy to judge                                                      |

The price: what is found differs by provider, and OpenRouter and Ollama have none. LangChain's package for OpenRouter drops the sources, and an answer without its sources can't be checked.

### The agent may change what its person may change

Turned down: asking "Shall I?" before each change, because the person has just asked for it. A card with Undo costs nothing when it was right. Turned down too: a separate list of rights for the agent. It would be a second copy of the rules, and one of them would be wrong one day.

### How much of the chat a model reads

A fixed 12,000 tokens was the first plan. It threw away most of what today's models can read, and was still too much for a small local one. A share of what the model can read fits both. It isn't all of it, because reading gets worse and slower with length, and 200,000 is where we stop.

Turned down: a setting for the share, because nobody could say what to put there. Turned down too: summarizing before each reply, because the person would wait for it.

### Search in PostgreSQL

Turned down: a vector database. One organization has thousands of items, and [pgvector's exact search](https://github.com/pgvector/pgvector) misses nothing at that size.

## The code

### FastAPI, grouped by domain

| Source                                                                                            | What it does                                                                                                                 |
| ------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| [Polar](https://github.com/polarsource/polar/tree/main/server/polar), the closest project to ours | A folder for each domain with endpoints, service, repository and schemas. "ALL database queries MUST be in repository files" |
| [Onyx](https://github.com/onyx-dot-app/onyx/tree/main/backend/onyx), an AI app                    | Separate folders for tools, skills, prompts, MCP and sign-in for agents                                                      |
| [FastAPI best practices](https://github.com/zhanymkanov/fastapi-best-practices)                   | Grouping by type "didn't scale well for our monolith"                                                                        |
| [FastAPI's own template](https://github.com/fastapi/full-stack-fastapi-template)                  | Grouped by type. A small starter                                                                                             |

**Folders only where a domain is big.** Polar keeps even large domains flat. Here a domain with three or more services has a `service/` and a `repository/` folder, because six files that all start with `service_` hide what they are about. Smaller ones stay flat, so nobody opens a folder to find one file.

`oauth/` sits beside `mcp/`, not inside it, as in both Polar and Onyx. Signing in is not part of the tools.

### Rules checked by a script

A rule in a document gets forgotten, by people and by AI. `scripts/check_structure.py` and the ESLint layers refuse the change instead. Claude Code's own docs say that instructions are [context, not enforcement](https://code.claude.com/docs/en/memory).

### Short AGENTS.md files

[AGENTS.md](https://agents.md) is read by most coding agents, and the nearest one wins, so `backend/` and `frontend/` have their own. `CLAUDE.md` holds one line that imports it. Claude Code recommends [under 200 lines](https://code.claude.com/docs/en/memory), because longer files are followed less.

### PostgreSQL as the job queue

Turned down: Celery, Dramatiq, or Redis as a queue. A job in the same database is saved together with the change that caused it, or not at all. It is also one service less for people who host it themselves.

### Indexes start with the parent

A comment's index starts with `post_id`, not `organization_id`. PostgreSQL's docs say it is ["often a good idea to index the referencing columns"](https://www.postgresql.org/docs/18/ddl-constraints.html#DDL-CONSTRAINTS-FK), and GitLab [requires it](https://docs.gitlab.com/development/database/foreign_keys/), with the key in first place.

Measured with 200 organizations, 200,000 updates, 40,000 posts and 200,000 comments:

| Delete          | `organization_id` first, or no index | The parent first |
| --------------- | ------------------------------------ | ---------------- |
| One draft       | 51 ms                                | 3 ms             |
| One person      | 96 ms                                | 3 ms             |
| An organization | 1,946 ms                             | 64 ms            |

Keys to `organizations` and `users` have no index for this. Organizations are rarely deleted and each table is read once, and Melos never deletes a user. An index more on every table would slow every write.

### The database keeps organizations apart too

Every query filters on `organization_id`, and one mistake there could still save a comment under the wrong organization. So a link inside an organization is a [foreign key on two columns](https://www.postgresql.org/docs/18/ddl-constraints.html#DDL-CONSTRAINTS-FK), `organization_id` and the id. It costs a unique index on each table that others point to: 305 MB of indexes instead of 262 with the data above, and 18 µs instead of 13 to save a comment.

Turned down: row level security, because PostgreSQL's [own checks of links skip it](https://www.postgresql.org/docs/18/ddl-rowsecurity.html), and triggers, which are code that does what a foreign key already does.

### Ids that sort by time

`uuidv7()` came with [PostgreSQL 18](https://www.postgresql.org/docs/18/functions-uuid.html). A random id lands anywhere in its index, and a new one that sorts by time lands at the end. Adding 2,000 rows to a million took 2 ms instead of 10, and wrote 0.3 MB of log instead of 10. The older ids stay valid beside the new ones. An id now says when its row was made, which the API says anyway. It was never a secret: links, keys and tokens are [random values of their own](/architecture/data-model#hashes-not-secrets).

### Fixed values, versions and reactions

- **Fixed values are `TEXT` with a `CHECK`.** Turned down: PostgreSQL's enums, which can't drop a value.
- **A version keeps its whole text,** as in [Outline](https://github.com/outline/outline/blob/main/server/models/Revision.ts). Turned down: keeping the differences, as [Discourse](https://github.com/discourse/discourse/blob/main/app/models/post_revision.rb) does. A post is 3,000 characters, and a whole text can be shown and restored without the ones before it.
- **A reaction is a row,** unique for a person, a comment and a kind, as in [Mattermost](https://github.com/mattermost/mattermost/blob/master/server/channels/db/migrations/postgres/000016_create_reactions.up.sql). Two people who react at once can't overwrite each other.

### One transaction for each request

`Session` uses FastAPI's [function scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/), so it ends "after the path operation function ends, but before the response is sent". The change is committed before the browser hears about it, and any error undoes all of it. With the default scope, the commit would run after the answer had been sent.

### Tests in five areas

12 of 14 projects we looked at have a real test suite. We test only where a mistake is silent and harmful: organizations staying separate, private chat and notes, sign-in, the queue, and the rules every table follows. They run against a real database. Everything else is proven by running it.

### No comments in the code

[Immich](https://github.com/immich-app/immich) bans them too. A comment that is wrong is worse than none, and AI tools add many. The reason for something belongs here. The only exceptions are marks that tools need, such as `# pyright: ignore[...]`, `eslint-disable`, and the version beside a pinned GitHub action.

### Versions held back on purpose

| Package    | Held at | Why                                                           |
| ---------- | ------- | ------------------------------------------------------------- |
| ESLint     | 9       | Three plugins inside `eslint-config-next` 16.5 don't allow 10 |
| TypeScript | 6.0     | `eslint-config-next` 16.5 asks for less than 6.1              |
| Mermaid    | 11      | The VitePress plugin allows 10 or 11                          |

### A proxy in the compose files

The website and the coding agents need one address, on a server and on a laptop. Caddy does it in ten lines and passes live updates on without holding them back. Turned down: sending agents through Next.js, which would put a second server between them and MCP.

## MCP

### Three tools

Every tool's text is read by the coding agent on every turn. Turned down: reading drafts, writing posts and adding notes from there. Those belong in Melos, where the person can see what happened.

### Sign-in of our own, on the MCP SDK's routes

A self-hosted Melos must work alone, so we turned down asking people to have an account with us, and hosted sign-in services. FastMCP warns that a full OAuth server ["should be avoided unless you have compelling reasons"](https://gofastmcp.com/docs/servers/auth/authentication). This is ours, and it is why we write as little of it as we can and why this area has tests.

The routes come from the MCP Python SDK. We tried them with version 2.4.1 in December 2026: sign-in works from start to finish, and a wrong PKCE verifier, a used code, an unknown redirect address and a token for another server are all refused.

Turned down: [Authlib](https://docs.authlib.org/en/latest/). It is a good library, but its server side supports only Flask and Django, and it isn't async. [Polar](https://github.com/polarsource/polar/blob/main/server/polar/oauth2/authorization_server.py) had to write its own adapter for it.

### Local embeddings by default

Anthropic sells no embeddings, so an install with only an Anthropic key would have no search by meaning. [FastEmbed](https://github.com/qdrant/fastembed) needs no GPU and no key.

### Errors go to Sentry, and only errors

Turned down: usage numbers, tracing, replays and logs. Each would send what people do or write to another company, and Melos promises not to. An error is needed to fix Melos, and it can be sent without anyone's text.

The website keeps its source maps, so any install gets readable errors without uploading anything. The code is public already.

## Open source

### AGPL-3.0-or-later

Turned down: Apache-2.0, which lets anyone sell a closed, changed version. With AGPL, whoever changes Melos and runs it for others must share the changes. Immich, Postiz, Plausible, Documenso and Mealie chose the same. The cost: some large companies avoid AGPL software. The Claude Code plugin runs on people's own computers and will be Apache-2.0.

### No contributor agreement

GitHub's terms already bring a contribution in under the repo's licence. We would need one only to sell Melos under another licence.

### A tag makes a release, a merge does not

Merging runs checks. Only a version tag builds images. An outside change can never reach a running server by itself.

### Pinned actions and a week's wait

Workflows name actions by commit, because [a tag can be moved](https://docs.github.com/en/actions/reference/security/secure-use). Dependabot waits seven days before suggesting a new version, so a hijacked release has time to be found.
