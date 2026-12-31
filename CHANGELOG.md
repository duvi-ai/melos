# Changelog

What changed in each release, for people who run Melos. A new major version means you have to do something by hand, and says what.

## 1.0.0

The first version we call finished. Coming from 0.1.9, there is nothing to do by hand.

- **Melos writes first and asks beside it.** You get a draft right away, with one question whose answer would make it better. Answer it, or post without it.
- **Ask for nearly anything in the chat.** Melos can change your posts, comments, launches and profile, and for an admin the organization, its teams and people. It has your role and nothing more. Every change is a card, most of them with Undo, and open pages follow at once.
- **It reads the web.** Ask what a competitor charges or paste a link, and the pages it used stand under the answer. This works with OpenAI, Gemini and Anthropic, through their own search, and there is nothing to set up. In a comment, `@melos` can check your post against a page you link. Ollama and OpenRouter can't.
- **See it think.** The chat shows what Melos is thinking and doing while it works, and folds it away once the reply starts. OpenAI's models show only the steps.
- **Errors can go to your own Sentry.** Off until you set `SENTRY_BACKEND_DSN` and `SENTRY_FRONTEND_DSN`. They carry the kind of error and where in the code it happened, never a message, a text, a name or an address.
- Drafts come much faster: 5 to 25 seconds instead of up to two and a half minutes, measured with Gemini 3.8 Flash.
- `@melos` looks around less before it answers a comment, so it gets stuck less often.
- Made-up reasons in a draft are found more often, and good sentences are no longer marked by mistake.
- A draft close to a colleague's post stays ready and asks which part is yours. Before, it was held back.
- A reply in the chat now reads about twice as much text as before, because the agent can do more. Providers charge less for the part that repeats.

## 0.1.9

- **A new launch says what Melos is doing.** It reads your team's updates, says whose work it is deciding from, and the posts appear by themselves. Before, there were only grey lines.
- **When the model isn't answering, the launch says so,** with the time of the next try and "Try now".
- **Ask for a launch in the chat.** Melos takes the facts from your team's updates, adds it and shows a card that opens it. As before, only a lead, an admin or the owner can add one.
- When Melos fills in what is true about a launch, it says where that came from and asks you to check each line.

## 0.1.8

- **Back brings you back.** Going back to a page finds it where you left it, with the rows you had loaded.
- **Comments don't make the page jump.** When someone else comments or your reply grows, what you are reading stays where it is. This was worst in Safari.
- Comments, replies and reactions show at once. If one can't be sent, your text is back in the field. A comment you just sent no longer disappears for a moment while others are writing.
- Everything you can press now changes when you point at it and when you press it. Icons say their name sooner, and also with the keyboard.
- The map of updates shows what an update is close to when you point at it, and walks there without waiting.

## 0.1.7

- Melos reacts to a comment that asks it something: 👀 while it works, ✅ when it changed the post. A question for you, or something it couldn't do, is still in words.

## 0.1.6

- **Calendar shows who posts what, and when.** One column for each day, with the person, the topic and the status, for any week. Drag a post of yours to another day, or use "Move to" in its menu, which also works on a phone and with the keyboard. Everyone else sees it move at once.
- **The map of updates shows more of how work hangs together.** Thin lines join updates that are close to each other, and small dots show what comes after them. Pressing one walks there, and those still close stay where they were. Long text scrolls inside the card.
- **Ask Melos in a comment.** Write `@melos` and what you want in a comment on your own post, such as "@melos handle all of these". It changes the post once, answers under the comments, and one Undo takes it back. When it needs something only you know, it asks, and you just reply.
- **Launches: one announcement told by several people.** A lead, an admin or the owner gives a launch a name, a day and what is true about it. Melos gives everyone who worked on it a different part and writes the drafts, spread over the following days. Change the facts or the day, and the posts follow. A post its author has edited is never overwritten.
- History shows who planned or moved a post, when it wasn't its author.
- On phones, the buttons of a comment no longer cover its words.

## 0.1.5

- Open menus stay with their button when the page scrolls or changes width.
- People shows all of someone's coding agents in the row. The card that covered it is gone.
- After you ask for a sign-in link, the page says that Melos is by invitation, in case no email comes. It says the same for every address.
- The docs are at https://docs.melos.duvi.ai, with guides for using Melos, running it and contributing.

## 0.1.4

- **Melos plans by itself.** Half an hour after the last update it looks whether there is a story in the work, books a day, writes the draft and tells you in the chat, with Undo. It also looks every morning at 08:00 and every Monday at 09:00, in each person's own time zone. Most of the time it says nothing, and never more than once a day. When two teammates have posts about the same feature within two days, one of them moves. "Write posts for me" in Profile turns all of it off.
- In the chat you can ask Melos to book a post for a day or move one.

## 0.1.3

- People shows which coding agents each person has connected, or "No agent yet".
- **Melos writes posts.** Ask in the chat, and the draft appears in Write a minute later, checked for facts, private words and words you never use. When a fact is missing, it asks one question in the post and in the bell, and your answer starts the draft again.
- **Melos changes posts.** Ask for a change, and only that part changes. The chat shows what is different, with Copy and Undo under the reply. What you type yourself is never replaced.

## 0.1.2

- Posts on Write are easier to read: the topic, with its day at the end of the line, and the state under it.
- A tab that was open before an update loads the new version when it has to. Before, "Sign out" did nothing there.
- Calendar and Launches open at once.

## 0.1.1

- Opening a post, and the tabs beside it, no longer wait for the server each time. The tabs on People don't either.
- You can send several chat messages in a row. They appear at once and arrive in order. One that didn't get through stays in the chat with "Try again", and is never there twice.
- Write has one filter button for all posts, deleted posts and everyone's posts. Its columns line up.

## 0.1.0

The first release, and an early one. It is for trying Melos with your own team.

- **New settings to fill in:** `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` and `MAIL_FROM`, because signing in and invites go by email. `.env.example` says what each one is.
- Search finds an update that says the same thing in other words, best first. It runs on your own server and needs no key. `EMBEDDING_MODEL`, `EMBEDDING_API_KEY` and `EMBEDDING_BASE_URL` are new and can stay empty, or point to OpenAI, Ollama or another server that speaks like OpenAI. After changing the model, run `python -m app.cli reembed`.
- **Melos answers in the chat** beside every page. Ask what people finished, tell it what to remember, or ask for words for a post. It looks things up before it answers, keeps notes you can see in Profile, and knows which post you have open. Only you can read your chat. If a reply fails, press "Try again".
- The chat needs a model: `MODEL`, `MODEL_API_KEY` and `MODEL_BASE_URL` are new and choose one from Anthropic, OpenAI, Google, OpenRouter or Ollama. Without it everything else works. `python -m app.cli check-model` says whether it works and how much it can read. `MODEL_CONTEXT_TOKENS` and `AGENT_MAX_ROUNDS` are new too and can stay empty. The model must be able to read 32,000 tokens or more.
- Gemini also works through Vertex AI: `MODEL=vertex:gemini-3.8-flash`, and no key. It uses the Google Cloud identity of your server, which needs the role Vertex AI User. Gemini models newer than this release think as little as the others in the chat, so they answer sooner and cost less.
- Write has your posts by week and an editor that saves as you type. If a post changes in two places at once, both texts stay and you pick one or join them. "Copy post" copies it for LinkedIn. Beside the post are Details with its day, Comments on the post or on chosen words, with replies and reactions, and History, where an older text can be restored.
- Profile holds what Melos needs to know about you: your job and what you care about, up to five things you wrote so it learns how you sound, words you never use, and notes only you can see. "Write posts for me" can be turned off. Everything saves by itself, and all of it is deleted when you leave. Settings has the organization's writing rules and private words.
- Press ⌘K or Ctrl K, or Search in the menu, to find a post, an update, a person or a page from anywhere.
- Updates open right in the feed, with the detail, the post they are in and a button to write one. "Close updates" opens a map: this update in the middle and the closest ones around it, so you can walk back through months of work. Search and filters moved to the top bar.
- The bell shows comments on your posts and replies to you as they arrive. Pressing one opens it, and it leaves the list once you answer or it is done.
- Setting up your profile saves your time zone. Before, it stayed on UTC.
- Deleting a post, a person or an organization stays fast when the database is large.
- Loading more of a list works when something in it changed meanwhile, and waiting invites load in pages.
- `docker compose ps` shows when the worker hangs or can't reach the database.
- Someone who is already signed in goes straight into Melos instead of seeing the sign-in page.
- The m comes to life while you sign in and set up. With Reduce Motion on it stands still.
- Emails have the Melos look: a card with the logo and one button.
- **A new service to run:** `worker`. It sends the emails and does everything else that takes time. `python -m app.cli jobs` shows what is waiting and what failed.
- **Another new service to run:** `redis`, for live updates. Nothing in it needs a backup. Both compose files start it. If you run the backend without them, set `REDIS_URL`.
- **`OWNER_EMAIL` is new and needed.** On a new server, that address signs in and sets up the organization in the browser. `python -m app.cli create-owner <email> <organization>` does the same without email, and prints a sign-in link.
- People, with roles, teams and invites.
- The website has its pages: sign in, join from an invite, Updates, Connections, People and Settings. The other pages say what will be on them.
- People and Updates change by themselves when someone else changes them. Use HTTP/2 at your proxy, because every open tab keeps one connection.
- Coding agents send updates and search them at `/mcp`. They connect through the browser, where you press Allow, or with a personal key from Connections. Claude Code sends an update by itself when something is finished. Codex does too, with one line that Connections shows you, and no longer asks before each update.
- **`PUBLIC_URL` must start with `https://`,** or be `http://localhost`. The server refuses to start otherwise.
- `/` opens the app now. The page that says "Melos is running" moved to `/status`.
- The website, the API and the database start and reach each other.
