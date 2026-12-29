# 26 The First Release

**Goal:** a stranger can host Melos from the docs alone, and we can put out a version without holding our breath.

## Read first

- [Git and Releases](/standards/git#releases), `.github/workflows/release.yml`
- [Self-hosting](/getting-started/self-hosting)

## Build

1. **One run through everything** on a fresh server: install, invite, connect a real agent, an update, a plan, a draft, an edit, a copy. Written down as a list, in Self-hosting.
2. **[Self-hosting](/getting-started/self-hosting), finished:** every command tried by hand, with an example for putting HTTPS in front with nginx and with Caddy, how to back up, restore and update, and what to do when it goes wrong.
3. **Backup and restore,** as two short commands. The restore is tried, not only written.
4. **`python -m app.cli check`:** looks at the settings, the database, Redis, email, the model and the public address, and says in plain words what is wrong.
5. **The size of it:** how much memory and disk it uses with 10 and with 100 people. Correct the numbers in Self-hosting.
6. **The pages that still say "planned"** now say what is.
7. **The [open questions](/architecture/open-questions)** marked "The first release" are answered.
8. **`CHANGELOG.md`** and the tag `v0.1.0`. A maintainer does this.

## Traps

- **Try the images from the release,** not the ones on your laptop. They run as a user with fewer rights, and without the development packages.
- **Update from an older version with data in it,** not only a fresh install.
- **On `arm64` too.** The local embedding model has its own build there.
- **Settings that are missing** must stop the start with a sentence, not with a page of errors.
- **The first person** must get in without email working. `create-owner` prints a link.
- **Look at everything once more as a stranger would:** no address of ours, no name of a customer, no secret, in the code, the docs, the pictures and the whole history.

## Done when

- [ ] Someone who never saw the project hosts it from the docs, on their own server, without asking us. Write down where they stopped, and fix it.
- [ ] A backup is restored on another server, and everything is there.
- [ ] Claude on the web connects to it.
- [ ] One organization can't reach another, tried by hand by someone who really tries.
- [ ] `gitleaks` over the whole history finds nothing.
- [ ] The record of where the images came from can be checked with `gh attestation verify`.
