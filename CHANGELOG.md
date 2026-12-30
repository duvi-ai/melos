# Changelog

What changed in each release, for people who run Melos. A new major version means you have to do something by hand, and says what.

## Unreleased

- Added a `worker` service (`python -m app.worker`) backed by a PostgreSQL job queue (`0002_jobs`), daily cleanup of done jobs older than 30 days, and `python -m app.cli jobs`.
- The website, the API and the database start and reach each other.
