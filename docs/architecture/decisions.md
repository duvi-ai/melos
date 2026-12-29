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

`oauth/` sits beside `mcp/`, not inside it, as in both Polar and Onyx. Signing in is not part of the tools.

### Rules checked by a script

A rule in a document gets forgotten, by people and by AI. `scripts/check_structure.py` and the ESLint layers refuse the change instead. Claude Code's own docs say that instructions are [context, not enforcement](https://code.claude.com/docs/en/memory).

### Short AGENTS.md files

[AGENTS.md](https://agents.md) is read by most coding agents, and the nearest one wins, so `backend/` and `frontend/` have their own. `CLAUDE.md` holds one line that imports it. Claude Code recommends [under 200 lines](https://code.claude.com/docs/en/memory), because longer files are followed less.

### PostgreSQL as the job queue

Turned down: Celery, Dramatiq, or Redis as a queue. A job in the same database is saved together with the change that caused it, or not at all. It is also one service less for people who host it themselves.

### One transaction for each request

`Session` uses FastAPI's [function scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/), so it ends "after the path operation function ends, but before the response is sent". The change is committed before the browser hears about it, and any error undoes all of it. With the default scope, the commit would run after the answer had been sent.

### Tests in four areas

12 of 14 projects we looked at have a real test suite. We test only where a mistake is silent and harmful: organizations staying separate, private chat and notes, sign-in, and the queue. They run against a real database. Everything else is proven by running it.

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

## Open source

### AGPL-3.0-or-later

Turned down: Apache-2.0, which lets anyone sell a closed, changed version. With AGPL, whoever changes Melos and runs it for others must share the changes. Immich, Postiz, Plausible, Documenso and Mealie chose the same. The cost: some large companies avoid AGPL software. The Claude Code plugin runs on people's own computers and will be Apache-2.0.

### No contributor agreement

GitHub's terms already bring a contribution in under the repo's licence. We would need one only to sell Melos under another licence.

### A tag makes a release, a merge does not

Merging runs checks. Only a version tag builds images. An outside change can never reach a running server by itself.

### Pinned actions and a week's wait

Workflows name actions by commit, because [a tag can be moved](https://docs.github.com/en/actions/reference/security/secure-use). Dependabot waits seven days before suggesting a new version, so a hijacked release has time to be found.
