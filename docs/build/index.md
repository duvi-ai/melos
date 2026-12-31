# Build Plan

Every task for version 1, in order. Each stands on the ones before it, and ends with something you can run and look at.

**Today:** people sign in by email, make an organization, invite others, and manage people, teams and settings. People and Updates change by themselves when someone else changes them. Coding agents connect from Connections, through the browser or with a personal key, and what they finish shows up in Updates, where search also finds it by its meaning. People write, discuss and copy posts by hand on Write. In the chat at the side, each person asks Melos what was done, tells it what to remember and has it write or move a post. Melos also looks at finished work by itself, picks a day, writes the draft and says so in one message.

## How to take one

1. Take the lowest number that isn't done. Open an issue with the Task form, and a branch.
2. Read the page, and everything under "Read first".
3. Build what it says, and only that. The names of tables, routes and tools are fixed in [Data Model](/architecture/data-model), [Routes](/reference/routes) and [Tools](/reference/tools).
4. If something is missing, wrong or contradicts another page, **stop and ask**. A wrong page is a bug, and finding it is part of the work.
5. Do everything under "Done when" and paste the real output in the pull request.
6. In the same pull request, tick the task below and update the pages that now describe something real.

[Working with an AI Agent](/getting-started/working-with-ai) has prompts that work.

## The tasks

### Ground

- [x] [01 The Job Queue](./01-jobs)
- [x] [02 Signing In](./02-sign-in)
- [x] [03 Organizations and People](./03-organizations)
- [x] [04 The App Opens](./04-app)
- [x] [05 Live Updates](./05-live-updates)

### Updates from coding agents

- [x] [06 Features and Updates](./06-updates)
- [x] [07 The MCP Server](./07-mcp)
- [x] [08 Browser Sign-in for Coding Agents](./08-oauth)
- [x] [09 The Updates and Connections Pages](./09-updates-page)

**After this:** a team can connect its coding agents and watch the work arrive.

### Understanding them

- [x] [10 Calling a Model](./10-model)
- [x] [11 Search and Close Updates](./11-search)
- [x] [12 The Map of Close Updates](./12-map)

### Posts

- [x] [13 Posts, Versions and Comments](./13-posts)
- [x] [14 The Write Page](./14-write-page)
- [ ] [15 Images and Video](./15-media)
- [x] [16 Profile, Voice and Notes](./16-profile)

**After this:** people can write, discuss and copy posts by hand.

### The agent

- [x] [17 The Agent's Loop](./17-agent)
- [x] [18 The Chat](./18-chat)
- [ ] [19 Drafting and Editing](./19-drafting)
- [ ] [20 Asking Melos in a Comment](./20-ask-in-comments)
- [ ] [21 Planning](./21-planning)
- [ ] [22 The Calendar](./22-calendar)

**After this:** Melos does what it is for. Use it for two weeks with three people before going on, and answer the [open questions](/architecture/open-questions).

### The rest

- [ ] [23 Reading the Web](./23-web)
- [ ] [24 Graphics](./24-graphics)
- [ ] [25 Launches](./25-launches)
- [ ] [26 The Claude Code Plugin](./26-plugin)
- [ ] [27 Version 1](./27-release)

## Not in version 1

Posting to LinkedIn or reading from it. Google sign-in. Billing. Slack. A phone app. Several languages in the interface. Reading email or source code. Summaries of a feature. Results of a post.
