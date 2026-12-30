<p align="center">
  <img src="docs/public/logo-3d.png" alt="" width="140">
</p>

<h1 align="center">Melos</h1>

<p align="center">Your team's work, told in everyone's own voice</p>

<p align="center">
  <a href="https://duvi-ai.github.io/melos/">Docs</a> ·
  <a href="#run-it-on-your-laptop">Run it</a> ·
  <a href="docs/build/index.md">Build plan</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

<p align="center">
  <img src="docs/brand/film.gif" alt="Someone keeps adding to their bus app: night, then a giant duck. Melos, a furry blue M, carries the app into an empty post, eats the words 'Excited to announce', and writes 'I kept missing my bus. So I built this.'" width="720">
</p>

In today's world, everyone is working with AI agents. These agents tend to develop things at such a pace that we can neither remember everything we shipped, nor market it fast enough. We face this problem daily at our own offices. Somewhere, development with AI agents has lost the human touch. In this project, we want to somehow bring the two together, with our own personal agents, who we talk to daily, guiding a central system to write the content for us. All of this is built on a codebase curated by the depth of understanding our team has developed over the years, by the community, and of course by these AI agents.

Melos turns finished work into LinkedIn posts. Coding agents such as Claude Code, Cursor and Codex send a sentence or two when something is done. Each person has one private agent that reads those updates, plans when to post, and drafts the post in that person's voice. They edit it, copy it and post it themselves.

- It never posts for you, and it never connects to LinkedIn.
- What you type is never overwritten.
- Your chat and your notes are yours alone. Everything else is open to your organization.
- It works with Anthropic, OpenAI, Google with or without Vertex AI, OpenRouter, or a model on your own machine.

> **Status: being built.** You can sign in, invite people and manage an organization. Updates and posts don't exist yet, and there is no release to install. [The build plan](docs/build/index.md) lists every task, in order.

## Run it on your laptop

You need Docker.

```bash
git clone https://github.com/duvi-ai/melos.git
cd melos
docker compose -f infrastructure/compose/docker-compose.dev.yml up --build --wait
```

Open http://localhost:3000. It should say "Melos is running". [Local setup](docs/getting-started/local-setup.md) covers the rest.

## Find your way around

| You want to               | Read                                        |
| ------------------------- | ------------------------------------------- |
| Understand what it does   | [The product](docs/architecture/product.md) |
| Change the code           | [CONTRIBUTING.md](CONTRIBUTING.md)          |
| Point an AI agent at it   | [AGENTS.md](AGENTS.md)                      |
| Pick up a task            | [The build plan](docs/build/index.md)       |
| See why it is built so    | [Decisions](docs/architecture/decisions.md) |
| Report a security problem | [SECURITY.md](SECURITY.md)                  |

## Licence

[AGPL-3.0-or-later](LICENSE). The name is covered by [TRADEMARK.md](TRADEMARK.md).
