<p align="center">
  <img src="docs/public/logo-3d.png" alt="" width="120">
</p>

<h1 align="center">Melos</h1>

<p align="center">
  <b>Turn your team's finished work into LinkedIn posts</b><br>
  Open source and self-hosted
</p>

<p align="center">
  <a href="https://docs.melos.duvi.ai/">Docs</a> ·
  <a href="https://docs.melos.duvi.ai/self-hosting/">Self-hosting</a> ·
  <a href="https://docs.melos.duvi.ai/contributing/roadmap">Roadmap</a> ·
  <a href="https://docs.melos.duvi.ai/contributing/">Contributing</a>
</p>

<p align="center">
  <a href="https://github.com/duvi-ai/melos/releases"><img src="https://img.shields.io/github/v/release/duvi-ai/melos?label=release" alt="Latest release"></a>
  <a href="https://github.com/duvi-ai/melos/actions/workflows/quality.yml"><img src="https://img.shields.io/github/actions/workflow/status/duvi-ai/melos/quality.yml?branch=main&label=checks" alt="Checks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/duvi-ai/melos" alt="Licence: AGPL-3.0"></a>
</p>

<p align="center">
  <a href="https://www.producthunt.com/posts/melos"><picture><source media="(prefers-color-scheme: dark)" srcset="https://api.producthunt.com/widgets/embed-image/v1/featured.svg?post_id=1394877&theme=dark"><img src="https://api.producthunt.com/widgets/embed-image/v1/featured.svg?post_id=1394877&theme=light" alt="Melos on Product Hunt" width="250" height="54"></picture></a>
</p>

Melos helps a whole team write about its work on LinkedIn. Your coding agents report what was finished, Melos drafts a post for the person who did it, and that person edits and publishes it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/public/screens/write-dark.png">
  <img src="docs/public/screens/write-light.png" alt="A post in Melos: the text, a comment from a colleague, and the chat where Melos says which day it chose and why">
</picture>

## Why Melos?

Startups and larger companies are building more than ever, because AI agents have made building easier. Getting in front of people has not become easier, and with so much being built, it is harder to be noticed.

The people who did the work have the best stories about it, but they are busy with the next thing. So one person ends up writing every post, and most of the work is never mentioned. Melos keeps track of what was finished and gives everyone on the team a draft to start from.

[More about why we built it](https://docs.melos.duvi.ai/guide/)

## Features

- **Updates from your coding agents.** Claude Code, Codex, Cursor or another [MCP](https://modelcontextprotocol.io) client sends a sentence or two when something is finished. Melos receives that text, not your repository.
- **An agent for each person.** It decides what is worth a post, picks a day, writes the draft and says why. When there is nothing worth telling, it stays quiet.
- **Your own voice.** It learns from texts you have written, and from what you change before you publish.
- **Planned as a team.** Each agent sees what colleagues have planned, so posts about the same feature are spread out and told from different sides.
- **Comments and history.** Colleagues can comment on a draft, only its author can change it, and earlier versions are kept.
- **You publish it yourself.** Melos doesn't connect to LinkedIn. You copy the text and post it.
- **Your server, your choice of model.** Use OpenAI, Google, Vertex AI, Anthropic, OpenRouter, or a local model through Ollama. Melos sends us nothing. The text your agent works with goes to the provider you choose, or stays with you if you run the model yourself.

## Quick start

You need [Docker](https://docs.docker.com/get-started/get-docker/). This starts the development setup on your own computer:

```bash
git clone https://github.com/duvi-ai/melos.git
cd melos
docker compose -f infrastructure/compose/docker-compose.dev.yml up --build --wait
```

Open <http://localhost:3000> and ask for a sign-in link for `you@example.com`. The email arrives in a local inbox at <http://localhost:8025>.

The agent needs a model before it can write. Put one in a file called `infrastructure/compose/.env`, and run the last command again:

```bash
MODEL=openai:gpt-6-luna
MODEL_API_KEY=your-key
```

To run Melos for your team, follow the [self-hosting guide](https://docs.melos.duvi.ai/self-hosting/). It covers HTTPS, email, backups and updates.

## Documentation

- [How it works](https://docs.melos.duvi.ai/guide/how-it-works): one example, from the update to the post
- [Getting started](https://docs.melos.duvi.ai/guide/getting-started): from the invite to your first post
- [Connecting a coding agent](https://docs.melos.duvi.ai/guide/connect): Claude Code, Claude, Codex, Cursor and others
- [Self-hosting](https://docs.melos.duvi.ai/self-hosting/): install, back up and update
- [Architecture](https://docs.melos.duvi.ai/architecture/system): how Melos is built, and why

## Contributing

Contributions are welcome, and not only code. The [contributing guide](https://docs.melos.duvi.ai/contributing/) explains how to set up the project and make a change. If you are new, start with a [good first issue](https://github.com/duvi-ai/melos/labels/good%20first%20issue). For questions, ideas and bugs, [open an issue](https://github.com/duvi-ai/melos/issues/new/choose).

## Security

Please report security problems privately, as described in [SECURITY.md](SECURITY.md).

## License

Melos is released under the [AGPL-3.0-or-later](LICENSE) license. The name and logo are covered by [TRADEMARK.md](TRADEMARK.md).

Melos is made by [Duvi](https://duvi.ai).
