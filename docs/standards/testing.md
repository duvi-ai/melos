---
description: 'What gets a test in Melos, and how everything else is proven.'
---

# Testing

## Five areas have tests

| Area                                      | Because                                                                                       |
| ----------------------------------------- | --------------------------------------------------------------------------------------------- |
| **Organizations staying separate**        | A missing filter shows no error. It shows someone else's data                                 |
| **Private chat and notes**                | The same                                                                                      |
| **Sign-in:** links, sessions, keys, OAuth | A mistake lets someone in, and nobody notices                                                 |
| **The job queue**                         | What matters is what happens when two workers race or one dies, which nobody sees by clicking |
| **The rules every table follows**         | A missing index or default shows no error. It only gets slow, later, on a full database       |

A change in one of these comes with its tests in the same pull request. Nothing else gets a test without an agreed issue. `tests/` has one file per area: `test_organizations.py`, `test_private.py`, `test_sign_in.py`, `test_jobs.py`, `test_database.py`. One that passes 400 lines becomes two, such as `test_sign_in_oauth.py`. `test_ready.py` shows the pattern.

## How they work

- Against a real PostgreSQL. `conftest.py` makes a new database, runs every migration, and drops it at the end.
- Through the front door: send a real request, look at the answer and at the database.
- **No mocks.** If a test needs a model or an email server, it is testing the wrong thing.
- Named after the promise: `test_a_member_of_another_organization_gets_a_404`.
- Each test makes its own organization, so they don't depend on order.

```bash
DATABASE_URL=postgresql+asyncpg://melos:only-for-this-laptop@localhost:5433/melos npm test
```

**A new test must be seen failing.** Break the code, watch it fail, put the code back. A test that can't fail proves nothing.

### The one that guards every route

`test_organizations.py` goes through every route with `fastapi.routing.iter_route_contexts(app.routes)`. `app.routes` alone doesn't show the ones of included routers, so a test on it finds nothing and passes. It first checks that it found some. For every path with `{organization_id}` it signs in as someone from another organization and expects a 404. A new route is covered the moment it exists. Don't add exceptions to it.

## Everything else is proven by running it

"Done when" in the issue says what to show. In general:

1. Start the real stack.
2. Do what a person would do, and what they would do wrong.
3. Look in the database at what was saved.
4. For a screen: 1440px and 390px, light and dark, keyboard only, and its empty, loading and error state.
5. Put the real output and screenshots in the pull request.

Say what you didn't check. "Not tried with OpenAI" helps. "Should work" doesn't.
