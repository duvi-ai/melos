# Contributing

Thanks for helping. A small fix can go straight to a pull request. For anything bigger, open an issue first and wait for a yes, so nobody builds something we can't take.

## Start

1. Read [AGENTS.md](AGENTS.md). The rules are the same for people and for AI tools.
2. Follow [Local setup](docs/getting-started/local-setup.md) until http://localhost:3000 says "Melos is running".
3. Branch from `main` and name the branch after the issue: `12-fix-copy-button`.

`npm install` also sets up two small git hooks. One formats the files you commit, the other checks the commit message.

## Your pull request

- **One change.** A fix and a cleanup are two pull requests.
- **One line commits** that end with the issue: `fix: keep line breaks when copying (#12)`.
- **Run `npm run check` and `npm test`.** The same checks run on GitHub.
- **Say how you checked it,** in your own words, with real output.
- **Add screenshots** at 1440px and 390px if a screen changed.
- **Fix the docs** your change makes wrong.

## What we say no to

- Posting to LinkedIn, logging in to it, or reading pages from it.
- Collecting anything new from a coding agent without an agreed issue.
- A setting for something that could have one good default.
- A new dependency for something small.
- Reformatting or renaming code the change doesn't need.

## Using AI

AI help is welcome. Say which tool you used, run the change yourself, and be ready to explain every line without asking the AI again. Write issues and replies in your own words. We close pull requests that clearly weren't run or understood.

## Reviews

A maintainer reads every pull request. Changes to sign-in, MCP, migrations or workflows need a code owner. We merge by squashing, so the pull request's title becomes the commit and follows the same format.

## Licence

There is no contributor agreement to sign. Your contribution is released under this repo's licence, [AGPL-3.0-or-later](LICENSE), and you keep your copyright.

Be kind. The [code of conduct](CODE_OF_CONDUCT.md) applies everywhere in this project.
