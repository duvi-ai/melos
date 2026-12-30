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
