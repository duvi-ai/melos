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
- At most 5 sign-in links an hour for one address, counted from `login_links`. The proxy limits addresses, and [Self-hosting](/getting-started/self-hosting) says how.

## What every page tells the browser

Set once, for all pages, in `frontend/next.config.ts`.

| Header                                            | Why                                                                           |
| ------------------------------------------------- | ----------------------------------------------------------------------------- |
| `Content-Security-Policy: frame-ancestors 'none'` | No other site can show Melos in a frame and trick someone into pressing Allow |
| `X-Content-Type-Options: nosniff`                 | The browser believes the type we send, and never runs a file as a script      |
| `Referrer-Policy: same-origin`                    | A site someone opens from Melos never learns the address of your server       |
| `Permissions-Policy`                              | Camera, microphone and location are off, because nothing uses them            |

## Opening addresses

The page reader and the metadata of an OAuth client fetch an address that someone else chose. Without care, that reaches the server's own network.

`clients/web.py` is the only file that does it:

- `https` only, port 443, no name or password in the address.
- Look the name up, refuse if **any** address isn't public (`ipaddress.ip_address(...).is_global`), and connect to the address that was checked, not to the name again.
- Follow at most three redirects, by hand, with the same check each time.
- Stop after 10 seconds or 2 MB.

## Text that isn't ours

Updates, comments, web pages and files are written by others. See [the agent's rules](/architecture/agent#text-that-tries-to-give-orders).

- No tool can post, email, delete, invite or change a setting, so there is little to win.
- Show text as text. Markdown never renders raw HTML, and links are `http` or `https` only.
- An uploaded file is judged by its bytes, not its name. Images are written again by Pillow, which also drops the place a photo was taken. SVG isn't accepted.
- Files are sent with `X-Content-Type-Options: nosniff`, after a permission check, never from a public address.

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
