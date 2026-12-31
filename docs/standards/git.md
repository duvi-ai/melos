---
description: 'Branches, commits, pull requests and releases in the Melos repo.'
---

# Git and Releases

## From an issue to main

1. **An issue** says what and why. What is planned is in the [roadmap](/contributing/roadmap).
2. **A branch** from `main`, named after it: `12-save-updates`.
3. **A pull request,** titled like a commit: `feat: save updates (#12)`. The template asks what it does, how it was checked and what it doesn't do.
4. **A review.** GitHub merges nothing without one approval. Only an admin can skip it. Sign-in, MCP, migrations and workflows need a code owner.
5. **Squash and merge.** One pull request is one commit on `main`.

`main` always works. Something half done is either useful alone, or stays on its branch.

## Commits

One line, in the style of [Conventional Commits](https://www.conventionalcommits.org), ending with the issue:

```text
feat: save updates from coding agents (#12)
fix: keep line breaks when copying (#40)
```

- Types: `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `style`, `revert`.
- No body and no trailers. The why goes in the pull request and in these docs.
- A hook checks the message and formats what you commit. Don't skip it with `--no-verify`. GitHub runs the same checks.

## Size

If a reviewer can't hold it in their head, it is too big. Around 400 changed lines is a good most, without lock files. A rename or a cleanup is its own pull request.

## Merging builds nothing

Merging to `main` runs checks. It doesn't deploy, and nobody's server changes.

## Releases

One version for the whole repo, in the style of [Semantic Versioning](https://semver.org).

1. A pull request moves "Unreleased" in `CHANGELOG.md` under the new version.
2. After the merge, a maintainer tags `main`: `v0.2.0`.
3. The tag builds both images for `amd64` and `arm64`, signs a record of where they came from, and writes the release.

Every pull request that people who host Melos would notice adds a line under "Unreleased", written for them. A new setting or a step they must take comes first.

## Workflows

- Name every action by its full commit, with the version after it as a comment: `# v7.0.1`. This is the one comment we want, because Dependabot reads it.
- Start with `permissions: {}` and give each job only what it needs.
- Never put `${{ }}` with text from outside into a `run:`. Pass it through `env:`.
- Never use `pull_request_target`.

## New versions of packages

Dependabot opens one pull request a week for the small updates of each kind, and one for each big jump. Merge them only when every check passes.

It leaves these alone, because they can't move on their own:

| What                           | Moves when                                                                     |
| ------------------------------ | ------------------------------------------------------------------------------ |
| Python, Node and `@types/node` | We decide to. The image, the types, the workflows and the docs change together |
| `eslint` and `typescript`      | `eslint-config-next` and the plugins it brings support the next big version    |
| `mermaid`                      | `vitepress-plugin-mermaid` supports the next big version                       |

When one of them can move, remove it from `ignore` in `.github/dependabot.yml` in the same pull request.
