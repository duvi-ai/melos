# 08 Browser Sign-in for Coding Agents

**Goal:** a person adds one address to their coding agent, a browser opens, they press Allow, and it works. No key to copy.

This is the most delicate task here. Take your time, and ask for a review early.

## Read first

- [Browser sign-in](/architecture/mcp#browser-sign-in) and [what the spec asks for](/architecture/mcp#what-the-spec-asks-for)
- The spec, fully: [authorization](https://modelcontextprotocol.io/specification/latest/basic/authorization), [client registration](https://modelcontextprotocol.io/specification/latest/basic/authorization/client-registration), [security](https://modelcontextprotocol.io/specification/latest/basic/authorization/security-considerations)
- The SDK's [example of a sign-in server](https://github.com/modelcontextprotocol/python-sdk/tree/main/examples/servers/simple-auth), and `mcp/server/auth/` in the installed package. It is short, and worth reading whole
- [Opening addresses](/standards/security#opening-addresses)

## Build

1. **Migration `0006_oauth`:** `oauth_clients`, `oauth_requests`, `oauth_codes`, `oauth_tokens`.
2. **`oauth/provider.py`:** one class that implements the SDK's `OAuthAuthorizationServerProvider`. Its methods call `oauth/service.py`.

   | Method                                                   | Does                                                                       |
   | -------------------------------------------------------- | -------------------------------------------------------------------------- |
   | `get_client`                                             | Reads the metadata document behind the client's id, and keeps it for a day |
   | `authorize`                                              | Saves the request for 10 minutes and returns `PUBLIC_URL/connect/<id>`     |
   | `load_authorization_code`, `exchange_authorization_code` | Gives the tokens                                                           |
   | `load_refresh_token`, `exchange_refresh_token`           | Gives new ones, and ends the old                                           |
   | `revoke_token`                                           | Removes the connection                                                     |
   | `register_client`                                        | Raises `NotImplementedError`                                               |

3. **`oauth/router.py`:** the routes from `create_auth_routes(...)` under `/oauth`, and **our own** `/.well-known/oauth-authorization-server`: the SDK's `build_metadata(...)`, with `issuer`, `client_id_metadata_document_supported=True` and `token_endpoint_auth_methods_supported=["none"]` set.
4. **`clients/web.py`:** opens an address safely. It needs `httpx`, which moves from the development packages to the real ones. Task 22 uses it too.
5. **The Allow page,** `/connect/[id]`: who is asking, which organization, what it may do, Allow and Cancel. Allow makes the connection and the code.
6. **The token check** from task 07 now also knows access tokens.
7. **A cleaning job** for old codes, requests and tokens.
8. More tests in `tests/test_sign_in.py`.

## Traps

We tried the SDK's routes with version 2.4.1. These are what we ran into:

- **The port changes.** Claude Code's [metadata document](https://claude.ai/oauth/claude-code-client-metadata) lists `http://localhost/callback` and then uses `http://localhost:53211/callback`. The SDK compares the whole address and refuses. Extend `OAuthClientInformationFull` and override `validate_redirect_uri`: for `http` on `localhost`, `127.0.0.1` or `[::1]`, ignore the port, as [RFC 8252](https://datatracker.ietf.org/doc/html/rfc8252#section-7.3) says. **Everything else must match exactly.**
- **Scopes.** A metadata document names no scope, and the SDK then allows none. Set `scope="updates"` on every client.
- **The issuer must be the same text everywhere,** down to the slash at the end. The SDK writes `https://melos.example.com/`. Compare the two `/.well-known` answers.
- **Revoking is off** unless you pass `RevocationOptions(enabled=True)`, and then `/oauth/revoke` simply isn't there.
- **`build_metadata` adds `/authorize` to the issuer.** Give it `PUBLIC_URL/oauth` and set `issuer` to `PUBLIC_URL` afterwards.
- **The SDK's own metadata route is at the wrong place for us** and lacks the metadata document flag. Leave it out, or it answers before ours.

And these are in the spec:

- **Refuse redirect addresses that aren't `https`,** except `http` on this computer. A `javascript:` one would run on our own site after Allow.
- **Send `iss` back** with the code and with Cancel, and say so in the metadata. The same text as the issuer.
- **No other site may frame the Allow page,** or it could be clicked without being seen.
- **`client_id` in the document must equal its address.** Refuse it otherwise. Refuse an address without a path, and one with a secret in the document.
- **The Allow page shows the website's name** from the client's id, not only the name it gives itself. Anyone can call themselves "Claude Code".
- **Refuse a request whose `resource` isn't ours,** and one without it. Keep it on the code and the tokens.
- **A code used twice** ends the connection it made. So does an old refresh token. Someone copied it. End it in a transaction that commits, and refuse after that. An error inside undoes the ending.
- **Swapping a code must be one statement,** like a sign-in link. The SDK loads first and exchanges after, so check again in the exchange.
- **`POST /connect/{id}` must come from the person who opened it.** The session cookie is `SameSite=Lax`, and it goes through our own proxy route.
- **No token in a log.** Look at uvicorn's access log for `/oauth/authorize`.

## Done when

Tests:

- [ ] The whole way through, with a real PKCE pair. A wrong verifier, `plain`, a used code, an old code and an unknown redirect address are each refused.
- [ ] A used refresh token ends the connection.
- [ ] A token of another server's `resource` is refused at `/mcp`.
- [ ] Opening an address refuses `http://`, `127.0.0.1`, `169.254.169.254`, `10.0.0.1`, `[::1]`, a name that points at one of them, and a redirect to one.

By hand, with real apps. Say the version of each:

- [ ] Claude Code: `claude mcp add --transport http melos http://localhost:3000/mcp`, then `/mcp`.
- [ ] Codex: `codex mcp login`.
- [ ] Cursor. Its official page couldn't be opened when this was written, so find out what it needs and write it in [MCP and Sign-in](/architecture/mcp).
- [ ] The test client in the SDK.
- [ ] After an hour, or with a short expiry for the try, the agent goes on without asking again.
- [ ] Removing it in Connections stops it at once.

If one of them needs Dynamic Client Registration, stop and ask. Don't add it by yourself.
