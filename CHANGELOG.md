# Changelog

What changed in each release, for people who run Melos. A new major version means you have to do something by hand, and says what.

## Unreleased

- **New settings to fill in:** `SMTP_URL` and `MAIL_FROM`, because signing in and invites go by email.
- **A new service to run:** `worker`. It sends the emails and does everything else that takes time. `python -m app.cli jobs` shows what is waiting and what failed.
- **Another new service to run:** `redis`, for live updates. Nothing in it needs a backup. Both compose files start it. If you run the backend without them, set `REDIS_URL`.
- `python -m app.cli create-owner <email> <organization>` makes the first person and their organization, and prints a sign-in link.
- People, with roles, teams and invites.
- The website has its pages: sign in, join from an invite, People and Settings. The other pages say what will be on them.
- People changes by itself when someone else changes it. Use HTTP/2 at your proxy, because every open tab keeps one connection.
- Updates and features, in the API only. Coding agents can send them once the MCP server is in.
- `/` opens the app now. The page that says "Melos is running" moved to `/status`.
- The website, the API and the database start and reach each other.
