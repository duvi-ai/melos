---
description: 'The twelve rules of the Melos code, for people and for AI agents.'
---

# Standards

The rules for people and for AI agents. Every rule here is one we would reject a pull request over.

| #   | Rule                                                  | Why                                                                                                         |
| --- | ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| 1   | **Every route and MCP tool has a schema**             | Anything from outside is untrusted until it is checked. [HTTP](./http)                                      |
| 2   | **No comments** in code or config                     | Names explain the code. These docs explain why. Only `.env.example` has them, for the people who fill it in |
| 3   | **Tests in five areas only,** against a real database | A mistake there is silent and harmful. [Testing](./testing)                                                 |
| 4   | **No mocks, stubs, fake data or placeholders**        | Fake data hides real bugs. Build it for real, or leave it out and say so                                    |
| 5   | **No workarounds**                                    | A workaround is next month's mystery. Fix the cause                                                         |
| 6   | **Nothing is kept in memory between requests**        | Two copies must run side by side. [Runtime](./runtime)                                                      |
| 7   | **No long dashes**                                    | House style. Use a full stop, comma, colon or brackets                                                      |
| 8   | **No dead code**                                      | Git remembers                                                                                               |
| 9   | **No extra scope**                                    | Every option is something to explain, test and keep                                                         |
| 10  | **One response shape, one error shape**               | Every client and every log search can rely on it. [HTTP](./http)                                            |
| 11  | **Docs change with the code**                         | A wrong page is worse than none, and AI agents build from these                                             |
| 12  | **Never write a secret down**                         | This repo is public, and so is its history. [Security](./security)                                          |

`npm run check` enforces what a script can. [Working with an AI Agent](/contributing/working-with-ai) says what it can't.

## In detail

| Page                      | Covers                                      |
| ------------------------- | ------------------------------------------- |
| [Structure](./structure)  | Where code goes                             |
| [HTTP](./http)            | Routes, schemas, responses, errors, paging  |
| [Data](./data)            | Models, queries, transactions, migrations   |
| [Runtime](./runtime)      | Settings, logs, waiting, several copies     |
| [AI](./ai)                | Prompts, tools, model calls                 |
| [Security](./security)    | What to protect, and how                    |
| [Testing](./testing)      | What gets a test, and how to prove the rest |
| [Frontend](./frontend)    | Layers, the kit, reading and changing data  |
| [Design](./design)        | How a screen looks and behaves              |
| [Git and Releases](./git) | Branches, commits, pull requests, versions  |
| [Writing Docs](./docs)    | How to keep these pages true                |
