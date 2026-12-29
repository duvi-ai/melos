# 25 The Claude Code Plugin

**Goal:** with one install, Claude Code is connected and reminds itself to send an update when something is finished.

## Read first

- Claude Code on [plugins](https://code.claude.com/docs/en/plugins/manifest-reference) and [hooks](https://code.claude.com/docs/en/hooks)
- [`send_update`](/reference/tools#send-update)

## Build

1. **`plugins/claude-code/`** with its own `LICENSE`, Apache-2.0, and README. Say so in the root README and in [Structure](/standards/structure).
2. **`.claude-plugin/plugin.json`,** with one question in `userConfig`: the address of your Melos.
3. **`.mcp.json`,** with that address: `${user_config.<name>}/mcp`. Signing in is the browser way from task 08.
4. **`hooks/hooks.json`:** a `Stop` hook that, once in a session and only if files changed, asks Claude whether something was finished that is worth sending.
5. **A way to add it from this repo,** as the docs above describe.
6. The Connections page offers it first for Claude Code.

## Traps

- **The hook must never go around in circles.** If `stop_hook_active` is true, let it stop.
- **Asking every time is the quickest way to be uninstalled.** Once in a session, never for a question that was only answered, and with one line that turns it off.
- **"No" is a fine answer.** The text must say so, or Claude sends an update about nothing.
- **It sends nothing by itself.** The hook only asks Claude, and Claude calls the tool, where the person can see it.
- **The hook reads nothing** from the files or the conversation, and sends nothing anywhere. Keep it short enough to read in a minute, because careful people will.
- **It must work on a Mac, Linux and Windows,** without anything to install. The docs say what a hook may be.
- **Only `plugin.json` goes in `.claude-plugin/`.** Everything else is at the plugin's root.

## Done when

- [ ] Someone who hasn't seen it installs it from the README alone. Say who, and where they stopped.
- [ ] After real work, one good update is sent. After a question, none.
- [ ] Over a normal day it asks at most once in each session.
- [ ] Tried on a Mac and on one other system. Say which.
