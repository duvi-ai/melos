# 07 The MCP Server

**Goal:** Claude Code, connected with a personal key, sends an update and finds others.

## Read first

- [MCP and Sign-in](/architecture/mcp), above all "Four settings that are easy to miss"
- [Tools](/reference/tools#for-coding-agents), for the exact texts
- The Python SDK on [mounting](https://py.sdk.modelcontextprotocol.io/run/asgi/), [deploying](https://py.sdk.modelcontextprotocol.io/run/deploy/) and [authorization](https://py.sdk.modelcontextprotocol.io/run/authorization/)
- [How Claude Code connects](https://code.claude.com/docs/en/mcp)

Add `mcp`, version 2 or newer. Most examples on the web are for version 1, where the class is called `FastMCP`. In version 2 it is `MCPServer`.

## Build

1. **`mcp/server.py`:** the server, its token check, its hostnames.

   ```python
   server = MCPServer(
       "Melos",
       instructions=INSTRUCTIONS,
       token_verifier=Tokens(),
       auth=AuthSettings(
           issuer_url=AnyHttpUrl(public_url),
           resource_server_url=AnyHttpUrl(f"{public_url}/mcp"),
           required_scopes=["updates"],
           validate_token_resource=True,
       ),
   )
   ```

2. **`mcp/tools.py`:** the three tools. Each opens a transaction, finds the caller's connection, calls a service, and returns a short text. The limits of each input are in its type, so the agent sees them in the schema and the SDK refuses what doesn't fit. `server.py` adds the tools with `server.add_tool(...)`.
3. **`main.py`:** adds the SDK's routes one by one, and runs `server.session_manager.run()` in the lifespan:

   ```python
   mcp_app = server.streamable_http_app(transport_security=...)
   for route in mcp_app.routes:
       app.router.routes.append(Route(route.path, endpoint=mcp_app))
   ```

4. **Personal keys** in `oauth/`: make, check, remove. The `O/connections` routes.
5. **`last_used_at`** on the connection, at most once a minute.
6. **Leaving** removes the person's connections.
7. Key tests in `tests/test_sign_in.py`.

## Traps

- **The tool finds who is calling** through `get_access_token()`. Put the connection's id in `subject`. Never add a person or an organization as an input.
- **Our own "not allowed" must be a `ToolError`,** or the coding agent only sees "Error executing tool". The SDK puts those words and the tool's name before our message too. Turn `AppError` into it in one place, and let everything else stay hidden.
- **Set `resource` on the `AccessToken`** for personal keys too. `validate_token_resource` refuses a token without it.
- **Don't mount it at `/`,** as the SDK's page shows. A mount catches everything we don't have, so our 404 loses its shape and `POST /ready` is a 404 instead of a 405. We tried both.
- **`allowed_hosts` needs the port** in development: `localhost:3000`. A 421 means this.
- **The database's transaction is ours to open.** `Session` doesn't work here.
- **Never print the key again.** Not in a list, a log or an error.
- `list_features` and `search_updates` get `read_only_hint=True`, so agents don't ask for permission each time. `send_update` says that it only adds and stays inside Melos: without `destructive_hint=False` and `open_world_hint=False` Codex asks before every update.
- **Agents send nothing unless the server's instructions ask for it.** We tried without: 0 of 6. With them, Claude Code did the right thing in 21 of 21 steps, a question and a rename among them. Codex doesn't treat them as a rule: 0 of 3, and 3 of 3 with a line in `AGENTS.md`.

## Done when

- [ ] Really connected: `claude mcp add --transport http melos http://localhost:3000/mcp --header "Authorization: Bearer melos_..."`, then ask it to send an update about something it did. Show the row.
- [ ] Ask it to save the same again: still one row.
- [ ] Ask it "what did the team do on handover?" and it uses `search_updates`.
- [ ] Tell it "send this update as Dev". The update is yours.
- [ ] A removed key is refused on the next call. So is the key of someone who left.
- [ ] A key of one organization finds nothing of another. This is a test.
- [ ] A wrong hostname gets a 421 and no token a 401 that names the metadata address.
