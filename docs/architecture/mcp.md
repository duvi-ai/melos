---
description: 'The Melos MCP server and its OAuth sign-in for coding agents.'
---

# MCP and Sign-in

Coding agents reach Melos over [MCP](https://modelcontextprotocol.io) at one address, `PUBLIC_URL/mcp`. It is part of the backend, so a self-hosted Melos has it without extra setup.

## Three tools

| Tool             | Does                                                                                   |
| ---------------- | -------------------------------------------------------------------------------------- |
| `send_update`    | Saves one update for the signed-in person                                              |
| `list_features`  | The features already in use, so the agent picks one instead of inventing a second name |
| `search_updates` | What anyone in the organization finished                                               |

Their exact inputs and texts are in [Tools](/reference/tools#for-coding-agents). They can't read chats or notes, write posts, invite anyone or change a setting. Adding a fourth needs an agreed issue.

**The sender is never an input.** It comes from the sign-in. If the text says "I'm Dev", it is still Riya's update.

**What to send is said once, in the tool's description:** finished work, a decision and why, a problem and how it ended. Never code, keys, customer names or private numbers. AI agents follow that most of the time. The rest is caught in two simple ways: a person can delete any update of theirs, and the fresh reader checks a draft before it is shown.

## Two ways to sign in

```mermaid
flowchart TD
    A[Coding agent] --> B{Is there a browser?}
    B -->|yes| O[Browser sign-in<br>OAuth 2.1]
    B -->|no: a server, CI| K[Personal key<br>made in Connections]
    O --> T[Token for one person,<br>one organization, one agent]
    K --> T
    T --> M["/mcp"]
```

Both end as a row in `connections`, and removing it in Connections stops the agent at once. Neither needs an account anywhere but on this server.

### Personal keys

`melos_` followed by 43 random characters, shown once. The agent sends it as `Authorization: Bearer ...`.

### Browser sign-in

```mermaid
sequenceDiagram
    participant A as Coding agent
    participant M as Melos
    participant B as Browser
    A->>M: POST /mcp, no token
    M-->>A: 401, WWW-Authenticate with the metadata address
    A->>M: GET /.well-known/oauth-protected-resource/mcp
    A->>M: GET /.well-known/oauth-authorization-server
    A->>B: Opens /oauth/authorize with a PKCE challenge
    B->>M: Signs in by email link if needed
    B->>M: Picks the organization, presses Allow
    M-->>A: One-time code
    A->>M: POST /oauth/token with the PKCE verifier
    M-->>A: Access token and refresh token
    A->>M: POST /mcp with the token
```

## What the spec asks for

From the [authorization spec](https://modelcontextprotocol.io/specification/latest/basic/authorization), its [client registration](https://modelcontextprotocol.io/specification/latest/basic/authorization/client-registration) and [security](https://modelcontextprotocol.io/specification/latest/basic/authorization/security-considerations) pages, protocol version 2026-07-28:

| Requirement                                                        | How we meet it                                                                                      |
| ------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------- |
| Protected resource metadata (RFC 9728)                             | The Python SDK serves it                                                                            |
| Only accept tokens meant for this server                           | Each token stores its `resource`, and `validate_token_resource=True`                                |
| Never pass a client's token on                                     | We call nothing with it                                                                             |
| PKCE with `S256`                                                   | The SDK's authorize route accepts nothing else                                                      |
| `code_challenge_methods_supported` in the metadata                 | Without it, clients must refuse to go on                                                            |
| Client ID Metadata Documents, where the client id is a web address | Yes, and the metadata says `client_id_metadata_document_supported: true`                            |
| Dynamic Client Registration                                        | Deprecated in this version. Added only if an agent we support still needs it                        |
| Show where the person goes next                                    | The Allow page names the host of the redirect address, and warns when it is this computer           |
| Say who answered (RFC 9207)                                        | `iss` goes back with every code and every Cancel, and the metadata says so                          |
| Redirect addresses are safe to open                                | Only `https`, or `http` on `localhost`, `127.0.0.1` and `[::1]`. Any other in a document is dropped |
| The Allow page can't be framed                                     | `frame-ancestors 'none'` on every page                                                              |
| Check the `Origin` header                                          | The SDK's `TransportSecuritySettings`                                                               |

## Who does what

| Part                                                                   | Done by                                                                                                                                                                |
| ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The MCP protocol, the 401, refusing a token meant for another server   | [The Python SDK](https://py.sdk.modelcontextprotocol.io/run/authorization/)                                                                                            |
| The authorize, token and revoke routes: PKCE, redirect address, expiry | The SDK's `create_auth_routes`, as in [its own example of a sign-in server](https://github.com/modelcontextprotocol/python-sdk/tree/main/examples/servers/simple-auth) |
| Storing codes and tokens, and reading Client ID Metadata Documents     | Ours, in `oauth/`: one class that implements the SDK's `OAuthAuthorizationServerProvider`                                                                              |
| The metadata at `/.well-known/oauth-authorization-server`              | Ours, built with the SDK's `build_metadata`. The SDK's own route doesn't say that metadata documents are supported                                                     |
| The sign-in and Allow pages                                            | Ours, in the frontend                                                                                                                                                  |

`oauth/` and `mcp/` stay two separate parts that meet only at the tokens. The SDK can also run sign-in inside the MCP server, with `auth_server_provider=`. Don't: its docs say ["new servers should not reach for it"](https://py.sdk.modelcontextprotocol.io/run/authorization/).

A metadata document is read again after a day. If the agent's website is down then, the stored copy is used, so nobody is signed out by someone else's outage.

## Four settings that are easy to miss

1. **The session manager must run in FastAPI's lifespan.** Joining an MCP app to ours turns off its own. Without `mcp.session_manager.run()`, the first call fails. ([Mounting](https://py.sdk.modelcontextprotocol.io/run/asgi/))
2. **The real hostname must be allowed.** Otherwise every request gets a 421. ([Deploying](https://py.sdk.modelcontextprotocol.io/run/deploy/))
3. **`stateless_http=True`** lets older agents work with several backends.
4. **FastAPI dependencies don't run for `/mcp`.** It is a separate app, so its token check is the SDK's `token_verifier`, and each tool opens its own transaction.

## Reachability

- Claude on the web, desktop and phone connects from Anthropic's servers, so Melos must be [on the public internet, port 443](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). Claude Code runs on the person's own computer and also reaches a private network.
- Browser sign-in needs HTTPS, or `localhost`.
- The `proxy` container sends `/mcp`, `/oauth` and `/.well-known/oauth-*` to the backend, and everything else to the frontend. So there is one address, also on your laptop: `http://localhost:3000`. That matters, because an agent refuses to sign in when the address it was given and the one in the metadata differ.

## Which agents we tried

Browser sign-in works with Claude Code 2.1.358 and Codex 0.180.0. Both use metadata documents.

We found no sign that Cursor supports metadata documents, and haven't tried it. Until someone does, Cursor connects with a personal key.

## Things that bite

- **The tool finds who is calling** through `get_access_token()`. Put the connection's id in `subject`. Never add a person or an organization as an input.
- **Our own "not allowed" must be a `ToolError`,** or the coding agent only sees "Error executing tool". The SDK puts those words and the tool's name before our message too. Turn `AppError` into it in one place, and let everything else stay hidden.
- **Set `resource` on the `AccessToken`** for personal keys too. `validate_token_resource` refuses a token without it.
- **Don't mount it at `/`,** as the SDK's page shows. A mount catches everything we don't have, so our 404 loses its shape and `POST /ready` is a 404 instead of a 405. We tried both.
- **`allowed_hosts` needs the port** in development: `localhost:3000`. A 421 means this.
- **Never print the key again.** Not in a list, a log or an error.
- `list_features` and `search_updates` get `read_only_hint=True`, so agents don't ask for permission each time. `send_update` says that it only adds and stays inside Melos: without `destructive_hint=False` and `open_world_hint=False` Codex asks before every update.
- **Agents send nothing unless the server's instructions ask for it.** We tried without: 0 of 6. With them, Claude Code did the right thing in 21 of 21 steps, a question and a rename among them. Codex doesn't treat them as a rule: 0 of 3, and 3 of 3 with a line in `AGENTS.md`.
- **The port changes.** Claude Code's [metadata document](https://claude.ai/oauth/claude-code-client-metadata) lists `http://localhost/callback` and then uses `http://localhost:53211/callback`. The SDK compares the whole address and refuses. Extend `OAuthClientInformationFull` and override `validate_redirect_uri`: for `http` on `localhost`, `127.0.0.1` or `[::1]`, ignore the port, as [RFC 8252](https://datatracker.ietf.org/doc/html/rfc8252#section-7.3) says. **Everything else must match exactly.**
- **Scopes.** A metadata document names no scope, and the SDK then allows none. Set `scope="updates"` on every client.
- **The issuer must be the same text everywhere,** down to the slash at the end. The SDK writes `https://melos.example.com/`. Compare the two `/.well-known` answers.
- **Revoking is off** unless you pass `RevocationOptions(enabled=True)`, and then `/oauth/revoke` simply isn't there.
- **`build_metadata` adds `/authorize` to the issuer.** Give it `PUBLIC_URL/oauth` and set `issuer` to `PUBLIC_URL` afterwards.
- **The SDK's own metadata route is at the wrong place for us** and lacks the metadata document flag. Leave it out, or it answers before ours.
- **`client_id` in the document must equal its address.** Refuse it otherwise. Refuse an address without a path, and one with a secret in the document.
- **The Allow page shows the website's name** from the client's id, not only the name it gives itself. Anyone can call themselves "Claude Code".
- **A code used twice** ends the connection it made. So does an old refresh token. Someone copied it. End it in a transaction that commits, and refuse after that. An error inside undoes the ending.
- **Swapping a code must be one statement,** like a sign-in link. The SDK loads first and exchanges after, so check again in the exchange.
- **`POST /connect/{id}` must come from the person who opened it.** The session cookie is `SameSite=Lax`, and it goes through our own proxy route.
- **No token in a log.** Look at uvicorn's access log for `/oauth/authorize`.
