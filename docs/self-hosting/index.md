---
description: 'Run Melos on your own server with Docker: install, HTTPS, email, AI provider, backups, restore and updates.'
---

# Self-hosting

This guide takes you from an empty server to a Melos your whole team can sign in to. Set aside about half an hour. Melos itself starts within a minute, and most of the time goes into the domain name and the email settings.

## Before you start

You need a server with 2 CPU cores and 4 GB of memory that has [Docker](https://docs.docker.com/engine/install/) with Compose on it, and a domain name that points to it. We use `melos.example.com` on this page.

You also need two things from other services. The first is an email server Melos can send through, because people sign in with a link they receive by email. The second is a key from an AI provider, unless you plan to run a model yourself with Ollama.

If people on your team want to connect Claude on the web, the desktop or the phone, the server has to be reachable from the public internet, because [Claude connects from Anthropic's servers](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). Claude Code connects from your own computer, so it is fine with a private network.

## What leaves your server

The text your agents work with goes to the AI provider you choose, and emails go out through your email server. When a coding agent signs in through the browser, Melos also reads a small file about that agent from its maker's website. Melos sends nothing to us. If you want to know about errors, you can have them [reported to your own Sentry](#see-errors-in-sentry), which is off until you set it up.

The provider charges you for what the agents write and read. You can see and limit that in your account there. With Ollama, the text stays on your own machines.

## 1. Get the release

```bash
git clone --branch v1.0.0 https://github.com/duvi-ai/melos.git
cd melos
cp .env.example .env
```

## 2. Fill in `.env`

Everything you can configure lives in this one file, and a comment above each line explains it. Most lines can stay empty. These are the ones Melos needs from you:

| Name                               | What to put                                                 |
| ---------------------------------- | ----------------------------------------------------------- |
| `MELOS_VERSION`                    | `1.0.0`                                                     |
| `PUBLIC_URL`                       | `https://melos.example.com`, without a slash at the end     |
| `SECRET_KEY`, `POSTGRES_PASSWORD`  | Run `openssl rand -hex 32` once for each                    |
| `SMTP_HOST` and the lines below it | From your email provider                                    |
| `OWNER_EMAIL`                      | Your own address. On a new server only this one can sign in |
| `MODEL`, `MODEL_API_KEY`           | Such as `openai:gpt-6-luna` and its key                     |

We have run Melos with OpenAI, Google, Vertex AI and Ollama. Anthropic and OpenRouter are supported, but [not yet tried with a real key](https://github.com/duvi-ai/melos/issues/104). The agent can also [read the web](/architecture/agent#reading-the-web) with OpenAI, Gemini and Anthropic, through their own search, which they bill with the rest.

You can leave out the model for now if you just want to look around. Everything works without it except the agent. The remaining settings are described in [Settings](/reference/settings).

## 3. Start it

```bash
docker compose up -d --wait
docker compose exec backend python -m app.cli check-model
```

The first command downloads Melos, starts it and returns once every part reports that it is healthy. The second one sends a short question to your model, so you know right away whether the key works.

## 4. Put HTTPS in front

Melos is now running, but only the server itself can reach it, at `127.0.0.1:3000`. A proxy in front of it handles HTTPS and passes everything on. If you don't have one yet, we recommend Caddy, because it gets the certificate for you and needs three lines. If you already run nginx, the second tab is very close to what we use ourselves.

::: code-group

```text [Caddy]
melos.example.com {
	header Strict-Transport-Security "max-age=31536000"
	reverse_proxy 127.0.0.1:3000
}
```

```nginx [nginx]
limit_req_zone $binary_remote_addr zone=melos_sign_in:10m rate=5r/s;

server {
    listen 443 ssl;
    http2 on;
    server_name melos.example.com;
    ssl_certificate     /etc/letsencrypt/live/melos.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/melos.example.com/privkey.pem;

    add_header Strict-Transport-Security "max-age=31536000" always;

    proxy_http_version 1.1;
    proxy_buffering off;
    proxy_read_timeout 1h;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;

    location / {
        proxy_pass http://127.0.0.1:3000;
    }

    location ~ ^/(sign-in|join|connect|oauth)(/|$) {
        limit_req zone=melos_sign_in burst=20 nodelay;
        limit_req_status 429;
        proxy_pass http://127.0.0.1:3000;
    }
}
```

:::

You can use any other proxy as long as it does the same four things. It has to pass on the `Host` header, and it must not buffer responses, or live updates reach people late. It should speak HTTP/2, because every open tab keeps one connection and a browser allows only six to one site over HTTP/1.1. Finally, it should limit how often one address may try to sign in. Melos already limits this for each email address, but only the proxy knows who is really calling. The nginx example includes this, and for Caddy there is [a plugin](https://github.com/mholt/caddy-ratelimit).

Both examples also send a `Strict-Transport-Security` header, which tells browsers to refuse plain HTTP for your domain for a whole year. It is a good thing to have, but leave it out until you are sure that HTTPS works.

## 5. Sign in

Open your address in a browser and sign in with the email you put in `OWNER_EMAIL`. Melos asks you to name your organization, and you become its owner. From then on you decide who gets in, because nobody can sign up on their own. Invite your colleagues from **People**, and send them to [getting started](/guide/getting-started).

If email isn't working yet, you don't have to wait for it. This command creates the first person and prints a sign-in link in the terminal:

```bash
docker compose exec backend python -m app.cli create-owner you@example.com "Your organization"
```

## Back up

Everything Melos knows is in its database, so a backup is a single file:

```bash
mkdir -p backups
docker compose exec -T postgres pg_dump -U melos -Fc melos > backups/melos-$(date +%F).dump
```

Let the server run this every night, and copy the files to another machine together with your `.env`. You can ignore Redis, because nothing in it needs to survive a restart.

## Restore

Restoring **replaces** everything in the database with what is in the backup. Put the name of your own file in the fourth line:

```bash
docker compose stop frontend backend worker
docker compose exec -T postgres dropdb -U melos --force melos
docker compose exec -T postgres createdb -U melos melos
docker compose exec -T postgres pg_restore -U melos -d melos --exit-on-error < backups/melos-2027-01-05.dump
docker compose up -d --wait
```

Try this once before you need it.

## Update

Read the [changelog](https://github.com/duvi-ai/melos/blob/main/CHANGELOG.md) and make a backup before you begin. Then fetch the new release, writing its version in place of `1.0.0`:

```bash
git fetch --tags
git checkout v1.0.0
```

Change `MELOS_VERSION` in `.env` to the same version, and start it:

```bash
docker compose pull
docker compose up -d --wait
docker compose restart proxy
```

The last line is easy to forget. Melos has a small proxy of its own, and it only reads its new settings when it restarts. If you ever need to go back to an older version, restore the backup you made while you were still running it, because changes to the database can't be undone.

## When it doesn't work

| You see                  | Do                                                                                  |
| ------------------------ | ----------------------------------------------------------------------------------- |
| No email arrives         | `docker compose exec backend python -m app.cli jobs` shows what is waiting, and why |
| The agent doesn't answer | `docker compose exec backend python -m app.cli check-model` says what is wrong      |
| Something else           | `docker compose ps`, then `docker compose logs backend worker`                      |

If none of this helps, [open an issue](https://github.com/duvi-ai/melos/issues/new/choose) and we will look at it with you. Please remove any keys and addresses from the log before you paste it.

## See errors in Sentry

You can skip this. With [Sentry](https://sentry.io), an error reaches you before someone has to tell you about it. Make two projects there, one for Python and one for Next.js, and put their DSNs in `.env`:

```bash
SENTRY_BACKEND_DSN=https://...
SENTRY_FRONTEND_DSN=https://...
```

Then run `docker compose up -d --wait`. Each one works without the other, and an empty one sends nothing.

Sentry gets the kind of error, where in the code it happened, the version of Melos, and the id of the request or job, which you can look up in your own log. It does **not** get the message of the error, because that can quote what someone wrote. It also gets no updates, posts, chats, prompts, names, email addresses, cookies or page addresses, and nothing about how people use Melos. Browsers send their errors to your server, which passes them on, so Sentry never sees anyone's IP address.

To show the original code of an error on the website, Sentry reads two kinds of file from your public address, the scripts and their source maps. On a private network it can't, and you see the shortened code instead.

## If you change it

Melos is under the [AGPL](https://github.com/duvi-ai/melos/blob/main/LICENSE). You are welcome to change it. If you then run your version for other people over a network, the license asks you to offer them its source code too.
