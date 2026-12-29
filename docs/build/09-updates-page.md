# 09 The Updates and Connections Pages

**Goal:** a team sees its work arrive, and anyone can connect a coding agent in two minutes.

## Read first

- [Design](/standards/design), above all "The pages" and "Every state"
- [Frontend](/standards/frontend#reading), `shared/lib/use-cursor-page.ts`, and the People page from task 04

## Build

**Updates**

1. A feed, newest first, by day with `DayDivider`. A row: the person, the headline, the feature, the time.
2. Pressing one opens it: the detail, who and when, and Delete if it is yours. Its address is `/updates?open=<id>`, so it can be shared. The place for close updates stays empty until task 12.
3. Search, and filters for feature, person and days. They live in the address too.
4. New ones arrive by themselves. If the person has scrolled down, show "3 new updates" at the top and don't move what they read.
5. More load as you scroll.

**Connections**

1. A settings page: your coding agents with their name and when they last sent something.
2. "Connect a coding agent" opens a dialog: pick yours, copy one command or address. For Claude Code, Claude, Codex, Cursor, and "Another one".
3. Under it, "Use a key instead", for a server without a browser. The key is shown once.
4. Rename and Remove behind the three dots.

## Traps

- **An empty feed is the first thing a new team sees.** One sentence on what will show up here, and the button that connects an agent. No example updates.
- **Text comes from outside.** Show it as text. A headline of 160 letters without a space must wrap.
- **The live signal has only an id.** Call `revalidate()`, which loads the first page. Ten signals in a second are one request. `coalesce` does that.
- **The commands must be the ones you really tried** in tasks 07 and 08. Don't write them from memory.

## Done when

- [ ] An update sent by a real coding agent appears on another person's open page without a reload.
- [ ] Someone who hasn't seen Melos connects their agent from this page alone. Say who tried and where they stopped.
- [ ] Deleting, filters, search, the shared address and Back all work.
- [ ] 1,000 updates still open and scroll smoothly.
- [ ] Screenshots of the feed, one open, the empty state, loading, and Connections, at both widths, light and dark.
