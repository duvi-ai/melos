# 02 Signing In

**Goal:** a person who exists gets a link by email, presses a button, and is signed in.

There is no password and no way to sign up. People arrive by invite, in the next task.

## Read first

- [Signing in](/standards/security#signing-in), [Who is asking](/standards/http#who-is-asking)
- [People and sign-in](/architecture/data-model#people-and-sign-in) in the data model
- [aiosmtplib](https://aiosmtplib.readthedocs.io/en/stable/)

## Build

1. **Migration `0003_users`:** `users`, `login_links`, `sessions`.
2. **`clients/mail.py`:** `send(to, subject, text, html)` over SMTP. It turns failures into the errors of `jobs/errors.py`.
3. **Settings** `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `MAIL_FROM` and `PUBLIC_URL`. `tests/conftest.py` sets them to fixed values, so the tests still need only `DATABASE_URL`.
4. **Mailpit in the dev compose file only,** pinned, with its page on `localhost:8025`. It catches every email and sends none.
5. **`auth/`:** the four routes in [Routes](/reference/routes), and `CurrentUser` in `dependencies.py`.
6. **`auth/tasks.py`:** `mail.sign_in`.
7. **`users/`:** `GET /me`, `PATCH /me`.
8. **`app/cli.py create-owner <email> <organization>`** makes the person and prints a sign-in link. The organization part comes in task 03. Until then it takes only an email.
9. **`tests/test_sign_in.py`**

Asking for a link:

```mermaid
flowchart TD
    A[POST /auth/links] --> B{More than 5<br>this hour?}
    B -->|yes| C[429]
    B -->|no| D[Save a row in login_links,<br>always]
    D --> E{Is the address known?}
    E -->|yes| F[Add the job in the<br>same transaction]
    E -->|no| G[Add a job that<br>does nothing]
    F --> H[204]
    G --> H
```

## Traps

- **The raw token mustn't be saved,** but the email job needs it, and payloads hold ids only. So the job makes the token: it creates it, saves its hash on the row, and sends it. The job also sets `expires_at`, so an email that was late still has its 15 minutes. If it runs twice, the newer link wins.
- **Opening the link must not sign in.** Email scanners open every link. The page shows a button, and the button sends the `POST`.
- **Put the token after a `#`** in the link: `PUBLIC_URL/sign-in/link#token=...`. What comes after `#` never reaches a server, so it is in no log.
- **Use it in one statement:** `UPDATE login_links SET used_at = now() WHERE token_hash = :h AND used_at IS NULL AND expires_at > now() RETURNING email`.
- **The answer for an unknown address must be the same,** also in how long it takes. Do the same writes: the job is added either way, and it looks up the address.
- **Email addresses** are compared in lower case and trimmed. Don't remove dots or `+` parts.
- **`last_used_at` on every request is a write on every request.** Update it at most once an hour.
- **Never test with real addresses.** Mailpit catches all of it. Use `riya@example.com`.

## Done when

`tests/test_sign_in.py`:

- [ ] A link works once. The second time is `LINK_EXPIRED`.
- [ ] A link older than 15 minutes doesn't work.
- [ ] Two requests with one link at the same moment: one session.
- [ ] A known and an unknown address get the same answer.
- [ ] A signed out or expired session is a 401.
- [ ] Neither the link's token nor the session's is anywhere in the database.

By hand:

- [ ] `create-owner` prints a link. A link asked for with `curl` shows up in Mailpit.
- [ ] With Mailpit stopped, the job tries again. When it is back, the email arrives.
