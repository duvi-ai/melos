---
description: 'Why we built Melos: building got easier, being seen got harder, and the people who did the work are the ones worth hearing from.'
---

# Why Melos

Melos is an open source, self-hosted tool that helps a whole team write about its work on LinkedIn. Coding agents report what was finished, Melos drafts a post for the person who did it, and that person publishes it. [How it works](./how-it-works) shows this with an example.

## Is it for you?

Melos fits a team that builds with coding agents and wants more than one person to talk about the work. It also works for one person, and for colleagues who don't write code.

It is the wrong tool if you want posts to be published automatically, need to post to several networks, or want statistics about views and likes. Melos does none of these.

## The problem

Building has become much easier. With AI agents, startups and teams in larger companies finish things every day, and some features go live the day they are planned.

Getting in front of people has not become easier. Everyone else is building more too, so there is more competing for the same attention, and a good product can go unnoticed. Inside the team it is hard to keep up as well. By Friday, nobody remembers everything that was finished since Monday.

What does get read is a person telling a real story. An engineer explaining how a bug fooled them for two days is more interesting than "we are excited to announce". Every team has stories like that, and the best person to tell one is the person it happened to.

They rarely do. They are busy with the next thing, they aren't sure anyone would care, and starting from an empty page is hard. So the posting is left to a founder or one colleague, who has to write about everyone's work, and when that person has a busy week, nothing is posted at all.

## What Melos does about it

We built Melos at [Duvi](https://duvi.ai) for our own team. It started from a simple observation: your coding agent was there when the work was done, so it can report what was finished.

It sends Melos a sentence or two, called an update. Everyone on the team can read the updates, which is useful even if nobody ever posts. Each person also has an agent inside Melos. It reads their updates, notices when there is a story in one, and writes a first draft in that person's voice. The draft is theirs to change, delete or publish.

This way the posts come from the whole team. The engineer writes about the bug, the designer about the version that was thrown away, and the person in support about the call that started it. Their agents see what the others have planned, so posts about the same thing are spread out and each tells a different part.

## Principles

A few choices follow from this, and they explain most of what you will and won't find in Melos.

**A person always publishes.** Melos doesn't connect to LinkedIn. You copy the text and post it yourself, so nothing goes out under your name that you haven't read. LinkedIn's [user agreement](https://www.linkedin.com/legal/user-agreement) doesn't allow automated access either.

**No work, no post.** Melos won't fill a quiet week with something made up. When a fact is missing, it asks you.

**Your words are never replaced.** If you and your agent change a post at the same time, you see both versions and choose.

**Open inside the team.** Everyone in your organization can see updates and drafts, because that is how people avoid repeating each other. Your chat and notes are [private](./roles-and-privacy).

**It runs on your server.** Melos sends us nothing. The text your agent works with goes to the AI provider you choose, or stays with you if you run the model yourself.
