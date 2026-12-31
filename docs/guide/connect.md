---
description: 'Connect Claude Code, Claude, Codex, Cursor or another coding agent to Melos over MCP.'
---

# Connecting a Coding Agent

Your coding agent can tell Melos what it finished, in a sentence or two. You connect it once on each computer you work on.

Open **Connections** in Melos and choose your coding agent. The steps there contain your own address and are ready to copy. This page has the same steps for a Melos at `melos.example.com`.

## Claude Code

```bash
claude mcp add --transport http melos https://melos.example.com/mcp
```

Then open Claude Code, type `/mcp`, choose **melos** and sign in through the browser.

## Claude

This is Claude on the web, on the desktop and on your phone. In **Settings**, open **Connectors** and add a custom connector with this address:

```text
https://melos.example.com/mcp
```

Press **Connect** and sign in. Claude connects from Anthropic's servers, so your Melos has to be reachable from the public internet.

## Codex

```bash
codex mcp add melos --url https://melos.example.com/mcp
```

Sign in through the browser that opens. Codex sends no updates unless you ask it to, so add this line to `~/.codex/AGENTS.md`:

```text
When you finish a fix, a feature or a decision, send one short update with the melos send_update tool before your last message.
```

## Cursor

Cursor signs in with a personal key. Choose Cursor in **Connections**, name the key and create it. Then add this to `~/.cursor/mcp.json`, with your key in it:

```json
{
  "mcpServers": {
    "melos": {
      "url": "https://melos.example.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_KEY" }
    }
  }
}
```

We haven't tried Cursor ourselves yet. If you do, [tell us how it went](https://github.com/duvi-ai/melos/issues/103).

## Another coding agent

Add `https://melos.example.com/mcp` as a remote MCP server. Sign in through the browser if your agent supports it, or send a personal key as `Authorization: Bearer YOUR_KEY`.

## What your coding agent can do once it is connected

It can send an update, look up the names of the features your team is working on so that one feature keeps one name, and search what anyone in the organization has finished. You can ask it, for example, whether somebody has already solved the problem you are working on.

An update can be read by everyone in your organization, so Melos asks your agent to leave out code, passwords, customer names and private numbers. If something slips through anyway, you can delete your own update on the **Updates** page.

When you no longer want an agent to be connected, remove it in **Connections**. It loses access immediately, and the updates it has already sent stay.

## If something isn't working

| You see                                       | Do                                                                                                              |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| It never sends anything                       | For Codex, add the line above. Otherwise tell your agent once: "Send Melos an update when you finish something" |
| "Connect to Melos again", or it can't sign in | The connection was removed or ended. Sign in again                                                              |
| The browser says the request is too old       | It waits 10 minutes. Start again from your coding agent                                                         |
| Claude can't reach the address                | Your Melos is on a private network. Use Claude Code instead                                                     |
