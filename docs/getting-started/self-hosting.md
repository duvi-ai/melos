# Self-hosting

::: warning Version 0.1.2 is an early release
It works, and later versions may still change how you run it. [Task 27](/build/27-release) finishes this page before version 1.
:::

## What you will need

- A server with 2 CPU cores and 4 GB of memory, and Docker with Compose.
- A domain name with HTTPS. Browser sign-in for coding agents doesn't work without it.
- An email server you can send through, for sign-in links.
- A key from an AI provider, or a model on your own machine.

If your team connects with Claude on the web, desktop or phone, the server must be reachable from the public internet, because [Claude connects from Anthropic's servers](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). Claude Code also works inside a private network.

## The shape of it

1. Get the release: `git clone --branch v0.1.2 https://github.com/duvi-ai/melos.git`, and copy `.env.example` to `.env`.
2. Fill in `.env`. The file says what each line is, and [Settings](/reference/settings) says more. Make secrets with `openssl rand -hex 32`.
3. `docker compose up -d --wait`
4. Point your HTTPS proxy at port 3000, for everything. Melos sorts it out inside. Pass the `Host` header on, use HTTP/2, and turn off buffering, or live updates arrive late. HTTP/2 matters because a browser opens at most six connections to one site over HTTP/1.1, and every open tab uses one for live updates.
5. Open your address and sign in with the one you put in `OWNER_EMAIL`. Melos asks for your organization, then for your name and job, and you are its owner.

If email doesn't work yet, `docker compose exec backend python -m app.cli create-owner you@example.com "Your organization"` makes the first person and prints a sign-in link.

Nobody can sign up on their own. `OWNER_EMAIL` works only while there are no people, and only for someone who can open its inbox. Everyone else joins by invite.

## Your proxy also has a job

Limit how often one address may call the sign-in and `/oauth` routes. Melos limits by email address, but only the proxy knows who is really calling.

Once HTTPS works for good, let it send `Strict-Transport-Security: max-age=31536000`. Browsers then refuse plain HTTP for your domain, for a year. Melos leaves that to you, because it is your domain.

## Keeping it

- **Back up** the database and the files, and try to restore them once. Redis needs none.
- **Update** by getting the new release, `git fetch --tags && git checkout v0.1.2`, raising `MELOS_VERSION` to match, then `docker compose pull`, `docker compose up -d --wait` and `docker compose restart proxy`. The proxy needs that last step to read its new file. Read the changelog first. Database changes go forward only, so make a backup before.

## What leaves your server

Only what you set up: text to the AI provider you chose, and email through your email server. If the agent may search the web, its search words go to the search service. Melos sends us nothing.

## If you change it

Melos is under the [AGPL](https://github.com/duvi-ai/melos/blob/main/LICENSE). If you run a changed version for others over a network, you must offer them its source.
