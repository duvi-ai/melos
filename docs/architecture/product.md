# The Product

Melos turns finished work into LinkedIn posts, each written in one person's own voice and timed so that teammates don't repeat each other.

::: warning Nothing here is built yet
These pages describe what to build. [The build plan](/build/) shows how far it is.
:::

## One day, start to finish

Riya is an engineer at Acme. It is Tuesday 22 December.

```mermaid
sequenceDiagram
    participant C as Coding agent
    participant M as Melos
    participant A as Riya's agent
    participant R as Riya
    C->>M: "Handover checks who is free before promising a person"
    M->>A: New work arrived
    A->>A: Customers are off until 4 January, so plan it for the 5th
    A->>R: "I've planned call handover for 5 January. What happens when nobody is free?"
    R->>A: "It says so. Better than hold music. And make it the 6th"
    A->>A: Moves it to the 6th and writes the draft
    A->>R: "Done. The draft is ready"
    Note over R: She edits it, copies it, and posts it herself
```

It did the work first, then told her. It asked one question, because only she knew the answer. She corrected it in plain words.

## The parts

| Part          | What it is                                                                                                    |
| ------------- | ------------------------------------------------------------------------------------------------------------- |
| **Updates**   | A live feed of what everyone finished, sent by their coding agents. No summaries, only the updates themselves |
| **The agent** | One for each person. It plans, writes, edits and answers in one endless chat                                  |
| **Posts**     | Drafts with a day, a history and comments. The person edits and posts them                                    |
| **Launches**  | One announcement told from several sides, one part for each person                                            |

## The pages

| Page        | What it is for                                                                   |
| ----------- | -------------------------------------------------------------------------------- |
| Write       | Your posts by day, the editor, and Details, Comments and History beside each one |
| Calendar    | Everyone's planned and posted posts, by week                                     |
| Launches    | An announcement and who tells which part                                         |
| Updates     | The live feed. Opening an update shows the ones closest to it                    |
| Profile     | About you, how you sound, your notes, your posting days                          |
| Connections | Your coding agents: connect, rename, remove                                      |
| People      | Members, roles, teams and invites                                                |
| Settings    | The organization's name, writing rules and private words                         |

The chat opens at the side of every page.

## Who can see what

|                                   | The person | Everyone else in the organization | Admins and owners |
| --------------------------------- | ---------- | --------------------------------- | ----------------- |
| Chat, notes, voice samples        | Yes        | No                                | No                |
| Updates                           | Yes        | Yes                               | Yes               |
| Calendar, drafts, comments, posts | Yes        | Yes                               | Yes               |
| History of a post                 | Yes        | No                                | No                |

Everything except chat and notes is open, because that is what makes the posts fit together: an agent can only avoid repeating a teammate if it can see the teammate's draft. Nothing ever crosses from one organization to another.

## Who can do what

| Role      | Can also                                            |
| --------- | --------------------------------------------------- |
| Member    | Write their own posts, comment on anyone's          |
| Team lead | Add and change launches                             |
| Admin     | Invite and remove people, change teams and settings |
| Owner     | Manage admins and owners, delete the organization   |

There is always at least one owner. Only owners change owners. Nobody changes their own role. Only the author edits a post, whatever their role.

## When someone leaves

Their sign-in and coding agents stop at once, and their waiting jobs are cancelled. Their posted posts, updates and comments stay, with their name. Their drafts, notes, voice samples and chat are deleted.

## What it never does

- Post to LinkedIn, sign in to it, or read it. LinkedIn's [user agreement](https://www.linkedin.com/legal/user-agreement) bans automated access.
- Collect source code, file contents, diffs, terminal output or conversations with a coding agent.
- Promise results. No "this will get more views".
- Fill an empty week. If there is nothing worth saying, the calendar stays empty.
- Send usage data to anyone.
