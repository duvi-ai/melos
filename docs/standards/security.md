---
description: 'What Melos protects and how: sign-in, organizations, addresses, text from others and secrets.'
---

# Security

Four things must never happen. Everything here serves one of them.

1. One organization sees anything of another.
2. Anyone but the owner reads a chat or a note.
3. Someone signs in as someone else, or keeps access after losing it.
4. Text written by a stranger makes Melos do something.

## Keeping organizations apart

- `CurrentMember` checks the address against the person's memberships on every request. Nothing is remembered from the last one.
- Every query filters on `organization_id`, and the checker refuses a repository function that doesn't take it.
- The same service answers the website, MCP and the agent, so there is one check to get right.
- A live update carries an id, never content.

## Signing in

| Thing                      | Rule                                                                                                               |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Sign-in link               | Works once, for 15 minutes. Asking for one gives the same answer whether or not the address is known               |
| The first person           | On a server without people, only `OWNER_EMAIL` gets a link. The person is made when the link is opened, not before |
| The page a link opens      | Shows a button. Opening it doesn't use the link up, because email scanners open every link                         |
| Session                    | 30 days. Ended by signing out, or by leaving the last organization                                                 |
| Personal key               | Shown once                                                                                                         |
| Codes and tokens of agents | A minute, an hour, 90 days. A refresh token works once, and using an old one ends the connection                   |

- Make random values with `secrets.token_urlsafe(32)`. Store only their SHA-256.
- Use a link, code or token up in one statement: `UPDATE ... WHERE used_at IS NULL RETURNING`. With a look first, two requests at once both win.
- The browser gets the session in a sealed, `httpOnly`, `SameSite=Lax` cookie, and never sees the token.
- No token is ever part of a path or a query, because those end up in logs. It is sent in a body.
- The website's route to the backend refuses a change that another site sent (`Sec-Fetch-Site`). Keep that check first.
- After signing in, go only to an address on this site, through `safeNext`.
- At most 5 sign-in links an hour for one address, counted from `login_links`. The proxy limits addresses, and [Self-hosting](/self-hosting/) says how.

## What every page tells the browser

Set once, for all pages, in `frontend/next.config.ts`.

| Header                                            | Why                                                                           |
| ------------------------------------------------- | ----------------------------------------------------------------------------- |
| `Content-Security-Policy: frame-ancestors 'none'` | No other site can show Melos in a frame and trick someone into pressing Allow |
| `X-Content-Type-Options: nosniff`                 | The browser believes the type we send, and never runs a file as a script      |
| `Referrer-Policy: same-origin`                    | A site someone opens from Melos never learns the address of your server       |
| `Permissions-Policy`                              | Camera, microphone and location are off, because nothing uses them            |

## Opening addresses

The metadata of an OAuth client comes from an address that someone else chose. Without care, that reaches the server's own network.

`clients/web.py` is the only file that does it:

- `https` only, port 443, no name or password in the address.
- Look the name up, refuse if **any** address isn't public (`ipaddress.ip_address(...).is_global`), and connect to the address that was checked, not to the name again.
- Follow at most three redirects, by hand, with the same check each time.
- Stop after 10 seconds or 2 MB.

## Text that isn't ours

Updates and comments are written by others. See [the agent's rules](/architecture/agent#text-that-tries-to-give-orders).

- No tool can post, email, delete, invite or change a setting, so there is little to win.
- Show text as text. Markdown never renders raw HTML, and links are `http` or `https` only.

## Secrets

- Never in code, compose files, workflows, docs, issues, logs or a prompt. The words `only-for-this-laptop` mark the values that aren't secret.
- `.env` is ignored by git. `.env.example` has names only.
- Pushed one by mistake? Replace the secret first. Removing it from git doesn't help, because it has been public.

## The supply chain

- Actions are pinned by commit, with no more rights than they need. `zizmor` and CodeQL check them.
- Packages are pinned, and Dependabot waits a week.
- A release image comes with a signed record of the commit and workflow that built it.

## What we don't do

No scanner looks for secrets inside updates. The tool's description says what not to send, people can delete what they sent, and a person reads every post before it goes out. Don't add one without an agreed issue.

## Things that bite

- **The raw token mustn't be saved,** but the email job needs it, and payloads hold ids only. So the job makes the token: it creates it, saves its hash on the row, and sends it. The job also sets `expires_at`, so an email that was late still has its 15 minutes. If it runs twice, the newer link wins.
- **Use it in one statement:** `UPDATE login_links SET used_at = now() WHERE token_hash = :h AND used_at IS NULL AND expires_at > now() RETURNING email`.
- **The answer for an unknown address must be the same,** also in how long it takes. Do the same writes: the job is added either way, and it looks up the address.
- **Email addresses** are compared in lower case and trimmed. Don't remove dots or `+` parts.
- **`last_used_at` on every request is a write on every request.** Update it at most once an hour.
- **"At least one owner" breaks with two at once.** Two owners who remove each other at the same moment both see two owners. Lock the organization's row with `FOR UPDATE` before counting.
- **An admin can't make an admin,** not even through an invite. Check the invite's role like a change of role.
- **`next=` can send people anywhere.** Use `safeNext`.
- **The page to return to is lost** on the way through the email. Asking for a link keeps it in an `httpOnly` cookie for 15 minutes, and signing in reads it.
