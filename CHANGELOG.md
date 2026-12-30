# Changelog

What changed in each release, for people who run Melos. A new major version means you have to do something by hand, and says what.

## Unreleased

### 0.9 Updates and Connections pages

- Added the `/updates` feed grouped by day (`DayDivider`), cursor paging on scroll (`ListMore`), search and URL-synced filters (`q`, `feature`, `person`, `days`), shareable detail drawer (`/updates?open=<id>`) with sender-only delete, scroll-aware live update banner (`coalesce` on `update` signals), empty state linking to `/connections`, and loading skeleton.
- Added the `/connections` settings page listing connected agents and last-used times, a "Connect a coding agent" dialog (Claude Code, Claude, Codex, Cursor, and Another one) with one-time personal key creation ("Use a key instead"), Rename and Remove actions behind the three dots, and loading skeleton.

### 0.8 Browser sign-in for coding agents

- Moved `httpx==0.29.0` to runtime dependencies and added `app/clients/web.py` (`https` only, port 443, public IPs only, IP-pinned TLS with SNI, up to 3 manual redirects, 10 s timeout, 2 MB limit).
- Added migration `0006_oauth` (`oauth_clients`, `oauth_requests`, `oauth_codes`, `oauth_tokens`), `app/oauth/provider.py` (`OAuthAuthorizationServerProvider` with RFC 8252 loopback port matching and Client ID Metadata Documents), `/.well-known/oauth-authorization-server`, `/oauth/authorize`, `/oauth/token`, `/oauth/revoke`, `GET` and `POST /connect/{request_id}`, and the daily `oauth.clean` job.
- Added the `/connect/[id]` Allow page (shows the client hostname, organization picker, and permission summary) and extended MCP token verification to accept OAuth access tokens.

### 0.7 MCP server

- Added `mcp==2.4.1` server at `/mcp` (`stateless_http=True`, DNS rebinding protection, bearer `TokenVerifier` checking `resource`, `session_manager.run()` in FastAPI lifespan, routes appended individually so Melos `404` and `405` answers stay intact).
- Added the three coding-agent tools: `send_update`, `list_features` (`read_only_hint=True`), and `search_updates` (`read_only_hint=True`), with sender derived from the connection and `AppError` converted to `ToolError`.
- Added personal keys (`melos_` + 43 characters, shown once, hashed in `connections`, `last_used_at` updated at most once a minute) and `/organizations/{organization_id}/connections` (`GET`, `POST`, `PATCH`, `DELETE`).

### 0.6 Updates

- Added `connections`, `features`, and `updates` (with generated `search` vector using `simple` and `english` configs and GIN index) in migration `0005_updates`.
- Added `features.find_or_create` (first spelling wins, conflict-safe), `updates.send` (24-hour per-person deduplication with advisory lock), `GET /organizations/{organization_id}/features`, `GET /organizations/{organization_id}/updates` (search, feature/person/day filters, cursor paging), `GET` and `DELETE /organizations/{organization_id}/updates/{update_id}` (sender only), and `update` live signals.
- Removing a member deletes their `connections` while keeping their `updates` with their name.

### 0.5 Live updates

- Added Redis (`redis:8.6.10-alpine3.23`, no disk persistence) and `REDIS_URL` to both compose files.
- Added post-commit signals (`app/events/service.py`) and SSE stream `GET /organizations/{organization_id}/events` with 60-second access re-checks and no held DB connection.
- Added one `EventSource` per tab (`LiveEventsProvider`) with exponential backoff reconnect and `useSignal(kind, handle)`. People refreshes automatically on `member` signals.

### 0.4 App

- Added the website screens: `/sign-in`, `/join`, `/people` (with Everyone, Invites, and Teams tabs plus team assignment), `/settings` (with canonical IANA time zone dropdown), organization switcher, first-minutes setup, `AppShell` with all eight menu pages, and moved the health check page to `/status`.
- Normalized legacy IANA time zone aliases (such as `Asia/Calcutta` to `Asia/Kolkata`) before validation and storage.

### 0.3 Organizations

- Added organizations, roles (`member`, `lead`, `admin`, `owner`), teams, invites (`mail.invite`), cursor-paged member lists, and `python -m app.cli create-owner <email> <organization>` (migration `0004_organizations`).

### 0.2 Sign-in

- New required settings: `SMTP_URL` and `MAIL_FROM` (STARTTLS is enforced when `SMTP_URL` includes a password or uses port 587).
- Added email-link sign-in (`POST /auth/links`, `POST /auth/sessions`, `DELETE /auth/sessions/current`), `GET` and `PATCH /me`, `python -m app.cli create-owner <email>`, migration `0003_users`, and Mailpit in the dev compose file.

### 0.1 Job queue

- Added a `worker` service (`python -m app.worker`) backed by a PostgreSQL job queue (`0002_jobs`), daily cleanup of done jobs older than 30 days, and `python -m app.cli jobs`.

### 0.0 Setup

- The website, the API and the database start and reach each other.
