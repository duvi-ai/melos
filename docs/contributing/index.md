---
description: 'How to contribute to Melos: ways to help, your first change step by step, and how we work.'
---

# Contributing

Thank you for helping with Melos. This page explains how to find something to work on, and how to get a change merged. If anything here doesn't work as described, please tell us, because that is a bug in the docs.

## Ways to help

You don't have to write code to help. We have never tried Melos with every coding agent and every AI provider, so if you use [Cursor](https://github.com/duvi-ai/melos/issues/103), or have a key for [Claude or OpenRouter](https://github.com/duvi-ai/melos/issues/104), an hour of trying it out would teach us a lot. If you like writing, pick a page here that confused you and make it clearer, using the link at the bottom of it. And if you enjoy working on prompts, the guides our agent writes with are plain Markdown files in `backend/app/agent/skills/`, and they strongly affect the drafts.

If you do want to write code, the [good first issues](https://github.com/duvi-ai/melos/labels/good%20first%20issue) are a comfortable place to begin. The bigger plans are on the [roadmap](./roadmap), and each of them has an issue where you can join in.

## Make your first change

1. **Get Melos running** with [local setup](./local-setup), which takes around ten minutes. Then read [the tour of the code](./tour).
2. **Pick an issue** and leave a comment, so that others know you are on it. A typo or a tiny fix doesn't need one. For something bigger, please wait for our answer, so that you don't build something we can't merge.
3. **Create a branch** from `main`, in your own fork if you aren't part of the team, and name it after the issue: `12-fix-copy-button`.
4. **Change one thing.** [Common changes](./recipes) shows which files belong to which kind of change.
5. **Try it yourself** in the browser, and then run the checks GitHub will run:

   ```bash
   npm run check
   npm test
   npm run docs:build
   ```

   The tests need to know where your database is. [Local setup](./local-setup#before-you-ask-for-a-review) has the line for that.

6. **Open a pull request** with a title like `fix: keep line breaks when copying (#12)`. Say what changed and how you tried it, and add pictures at 1440 and 390 pixels wide if a screen looks different.

A maintainer reads every pull request. Your branch becomes one commit when we merge it, so there is no need to keep your commits tidy.

## Project conventions

There are no comments in our code, and the checks will complain if you add one. We try to choose names that explain themselves, and the reasons behind a decision live in these docs, where more people find them.

We also have fewer tests than you might expect. They cover the five areas where a mistake would hurt somebody without anyone noticing, such as one organization seeing another's data. We check everything else by running it, which is why we ask how you tried your change. [Testing](/standards/testing) explains how we got there.

Finally, every file has a fixed place, and a script checks that too. This way you always know where to look. The [standards](/standards/) have the full list of rules, with a reason for each.

## Out of scope

We won't add anything that posts to LinkedIn, signs in to it or reads it. We won't collect more from coding agents than we do now without a public discussion first. We are also slow to add new settings, because most of the time a good default helps more people, and we would rather not merge a pull request that tidies up code its change doesn't touch.

## Using AI tools

AI tools are welcome, and we use them every day. Say which one you used, run the change yourself, and be ready to explain it in the review. [Working with an AI agent](./working-with-ai) shows how we go about it.

## Get help

If you are stuck, ask in the issue you are working on, or [open a new one](https://github.com/duvi-ai/melos/issues/new/choose). The exception is a security problem, which you should send us as [a private report](https://github.com/duvi-ai/melos/security/advisories/new) so that we can fix it before others learn about it.
