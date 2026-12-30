# Changelog

What changed in each release, for people who run Melos. A new major version means you have to do something by hand, and says what.

## Unreleased

- Added organizations, roles (`member`, `lead`, `admin`, `owner`), teams, invites (`mail.invite`), cursor-paged member lists, and `python -m app.cli create-owner <email> <organization>` (migration `0004_organizations`).
- New required settings: `SMTP_URL` and `MAIL_FROM` (STARTTLS is enforced when `SMTP_URL` includes a password or uses port 587).
- Added email-link sign-in (`POST /auth/links`, `POST /auth/sessions`, `DELETE /auth/sessions/current`), `GET` and `PATCH /me`, `python -m app.cli create-owner <email>`, migration `0003_users`, and Mailpit in the dev compose file.
- Added a `worker` service (`python -m app.worker`) backed by a PostgreSQL job queue (`0002_jobs`), daily cleanup of done jobs older than 30 days, and `python -m app.cli jobs`.
- The website, the API and the database start and reach each other.
