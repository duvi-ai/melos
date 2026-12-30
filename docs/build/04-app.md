# 04 The App Opens

**Goal:** a person signs in through the website and lands in the app, with the menu, their organization, and the People and Settings pages.

## Read first

- `frontend/AGENTS.md`, [Frontend](/standards/frontend), [Design](/standards/design)
- The code in `widgets/app-shell`, `widgets/auth-shell` and `shared/ui/layout/SettingsSection.tsx`
- Next's own docs in `frontend/node_modules/next/dist/docs/`, on route groups, `cookies()` and Server Actions

## Build

1. **Sign-in pages** with `AuthShell`: `/sign-in`, which asks for the address and then says to look at your email, and `/sign-in/link` with a token, which shows the button. `/join` for an invite.
2. **Writing the session:** a Server Action calls the backend and then `writeSession`. The four calls without a session go this way: `/auth/links`, `/auth/sessions`, `/invites/look` and `/invites/accept`. Everything else goes through `/api/backend`.
3. **`app/(app)/layout.tsx`:** reads the session, `/me` and the organization, and puts `AppShell` around every page. Without a session it goes to `/sign-in?next=...`.
4. **The current organization** in a cookie, checked on the server against `/me`. `OrganizationSwitcher` in the menu lists the others and makes a new one.
5. **People:** members, roles, teams, invites. Search appears with more than 12 people.
6. **Settings:** name, time zone, deleting the organization. Writing rules and private words come with the agent.
7. **The first minutes:** a new person is asked their name and job. Nothing else. A new organization asks its name.
8. The eight menu entries lead somewhere. A page that isn't built yet shows `EmptyState` with one honest sentence, and its task replaces it.
9. The root address goes to `/write`, and `views/status` moves to `/status`. **The "stack" check in `quality.yml` looks for "Melos is running"** at the root. Change it to `/status`.

## Traps

- **Read the token after `#` in the browser,** then remove it from the address with `history.replaceState`.
- **`next=` can send people anywhere.** Use `safeNext`.
- **The page to return to is lost** on the way through the email. Asking for a link keeps it in an `httpOnly` cookie for 15 minutes, and signing in reads it.
- **A cookie can't be written while a page renders,** only in a Server Action or a route handler. An ended session is cleared in one of those.
- **Hide what a role can't do, and still let the backend refuse it.** Hiding isn't permission.
- **A role that changed while the page is open** gives a 403. Show it beside the button.
- The proxy route answers `UNAUTHORIZED` when the session ended. Send people to sign in and bring them back.

## Done when

- [ ] Invite, accept, sign in, sign out and switch organization all work in the browser, from Mailpit's emails.
- [ ] As a member, nothing for admins is visible, and calling its route by hand is a 403.
- [ ] The token is in no page source, no client bundle, no address and no log. Say how you looked.
- [ ] Screenshots of sign-in, People and Settings at 1440px and 390px, light and dark.
- [ ] Everything works with the keyboard only.
- [ ] `docker compose up --wait` and the changed check pass.
