---
description: 'How Melos screens look and behave: logo, order, words, colour and states.'
---

# Design

How every screen looks and behaves. The values are in `frontend/app/tokens/`, and the parts are in [the kit](./frontend#what-is-already-here).

Before you design a screen, open the ones that exist. A new one should look like it was always there. **Every button, note and badge has to earn its place.** When in doubt, leave it out.

## The logo

The logo is an m with a face. It is the agent people work with, so it is friendly and never a robot.

| File                                | For                                                                  |
| ----------------------------------- | -------------------------------------------------------------------- |
| `docs/public/logo.svg`              | The docs, and anything small or printed                              |
| `frontend/app/icon.svg`             | The browser tab and the sign-in pages. Same file                     |
| `frontend/app/apple-icon.png`       | A phone's home screen                                                |
| `backend/app/clients/mail/logo.png` | The top of an email                                                  |
| `docs/public/logo-3d.png`           | The README, the docs' first page, announcements                      |
| `docs/public/social.png`            | The picture under a shared link                                      |
| `docs/brand/melos.blend`            | The source of the 3D one, for Blender                                |
| `docs/brand/film.gif`               | The short film in the README                                         |
| `docs/public/screens/`              | Pictures of the app for the README and the docs, with made-up people |

- The blue is `#1069cf`, and the face is white. On that blue, swap them.
- Use the 3D one only at 100 pixels and up.
- Keep a quarter of its width free around it. Never stretch, tilt or outline it, or give it another face. The one that comes to life, below, is the exception.
- Inside the app, the menu shows the organization's name, not our logo.

[TRADEMARK.md](https://github.com/duvi-ai/melos/blob/main/TRADEMARK.md) says who may use it.

## The m comes to life

While people sign in and set up, `Melos` from `shared/ui/brand` acts out the step: it carries the email away, holds the key, holds up a sign with the organization's name, wears a name badge, and cheers once at the end. It looks where you type or point, and you can grab it.

- Only there. In the app people work, and a face that moves gets in the way.
- It never holds up a step for longer than its run with the email, and no information is only in the picture. Screen readers skip it.
- With Reduce Motion on it stands still and can't be grabbed.

## Emails

Every email is a `Card` from `backend/app/clients/mail/card.py`: a heading, one line, one button, and why the person got it. A new one fills in the words, never its own HTML.

- The logo travels inside the email, because a server on a private network can't show Gmail a picture. The words say everything without it.
- Tables and inline styles only, and the device's own font. Many email apps drop the rest.
- The card escapes every value, so a name can't add a link.
- Look at a new one in Mailpit, at computer and phone width.

## Order on a screen

Every screen has one job, and the eye lands on it first.

- One filled button in view. If two actions are equal, outline both.
- Text is main or muted. There is no third grey.
- Separate with space first, then a line. Never a card inside a card.
- Rare actions sit behind three dots.

## Text

| Use                           | Font       | Computer | Touch   | Weight     |
| ----------------------------- | ---------- | -------- | ------- | ---------- |
| Title on sign-in and setup    | Manrope    | 26 / 32  | 22 / 28 | 600        |
| Section heading               | Manrope    | 17 / 24  | 17 / 24 | 600        |
| Page header                   | Manrope    | 15 / 22  | 16 / 24 | 600        |
| Setting heading               | Geist      | 15 / 22  | 16 / 24 | 500        |
| The text of a post            | Geist      | 15 / 24  | 16 / 26 | 400        |
| Buttons, menus, labels, lists | Geist      | 13 / 20  | 13 / 20 | 500        |
| Supporting text               | Geist      | 13 / 20  | 13 / 20 | 400, muted |
| Fields                        | Geist      | 13 / 20  | 16 / 24 | 400        |
| Commands                      | Geist Mono | 13 / 20  | 13 / 20 | 400        |

Fields are 16 on touch because iPhones zoom in on anything smaller. Never shrink text to make it fit.

## Colour

Each colour means one thing. Use the token named after the meaning.

- The main action, focus and links share the accent. Orange needs attention. Green is done. Red deletes, or failed.
- **Never colour alone.** A status always has a word.
- A person's colour marks whose something is. It never fills a page or a button.
- Text has a contrast of at least 4.5 to 1, and the focus ring 3 to 1. Everything you can press shows the ring when you use the keyboard. A field you type in turns its own border blue instead.
- Light and dark follow the computer.

## Sizes

Everything sits on a 4 pixel grid.

| What                     | Computer | Touch   |
| ------------------------ | -------- | ------- |
| Buttons and fields       | 36 high  | 44 high |
| Menu rows                | 30 high  | 44 high |
| Page header              | 44 high  | 44 high |
| Page edge                | 24       | 16      |
| Between related controls | 8        | 8       |
| Between groups           | 28       | 28      |

Hover and press change the colour, never the size or place.

## Buttons and fields

- **No button for something that can already be done.** Writing `@melos` again is "try again", pressing the open thing again closes it. Before adding one, say what can't be done without it.
- The label says what happens and starts with a verb: Copy post.
- A busy button shows a spinner, keeps its width, and can't be pressed twice.
- An icon alone is for actions people already know: back, undo, close. It always has a spoken name and a tooltip.
- A label sits above every field. The text inside it is an example, never the label.
- An error goes right under its field, says how to fix it, and clears when you type.
- Menus open from the button that was pressed, on phones too.

## The pages

**Lists** have one row shape: who, what, status. The whole row is the button. More loads as you scroll, with no "Show more".

**The list on Write** shows last week and the five after it, by week. Search and one filter button stand on top of it: planned, all or deleted posts, and yours or everyone's. A row is the topic with its day at the end of the line, and the state under it. A long topic is cut, never wrapped, so every row has the same height. One line runs under the tops of all three columns, and their texts start where the page's title starts. An empty list says so once. On a narrow screen the list and the post are two pages, with back in the header.

**The calendar** is one week: a column for each day from Monday to Friday, and a weekend day only when something is on it. A card is the person, the topic, the status and the open comments. Your own come first in each day, then eight at most and a count that opens the rest. Only your own posts that aren't posted yet can be dragged or have a menu. A move shows after it is saved, and a reason stands in the card when it fails. A day from today on without a post of yours ends with "New post". The week, the person and the team live in the address, and in another week "Today" stands above the columns. In a narrow window the days stand under each other, and it opens at today.

**Launches** has the shape of a settings page: "Coming up", then "Launched", one row for each with who takes part and the day. A launch opens as a page of its own with the day and the facts, and under them who covers what. Pressing a row there opens the post, and its menu changes the part, the day, or leaves the person out. Members see the same page without the fields and menus.

While Melos plans the posts, their place says in words what it is doing, beside its face. **Grey lines are for what is there in a moment.** A wait of up to a minute says what is happening, how long it usually takes and that you can leave. When something is wrong, it says what, and when it is tried again.

**Settings pages** (Profile, Connections, People, Settings) are one centred column, 768 wide. A group is a heading, at most one line under it, and one card. Adding something is the card's last row.

- **What you type there saves by itself** when you leave the field, with a quiet "Saved" beside its name. Only a dialog has a Save button. If it can't be saved, the text stays and the reason stands under the field.
- **A person's row on People** says who they are, their job, their team and the coding agents they connected, or "No agent yet". It is plain text that wraps onto a second line, so nothing is hidden behind a press. Everyone sees the names, and only the person sees the rest on Connections.
- **A list of words** is one field with the words inside it. Enter or a comma adds one, × or Backspace removes it.
- **A longer text of your own,** such as a note, is a row of two lines at most. Pressing it opens it in a dialog, with Delete on the left.
- **No setting for what the agent can judge itself,** such as days and pace. Consent is a setting, because it is never a guess.

**The editor** is the one raised card on Write. The post looks like it will on LinkedIn, and the tools around it are clearly not part of it. A change is asked for in the chat. While Melos writes the first text, the card shows grey lines and "Melos is writing this", and "Edit text" still works. A question of Melos stands under the text, small, with a field for the answer. It takes the place of the text only when there is none. Details, Comments and History sit at the side.

- "Edit text" puts the cursor in the post and turns into "Done". Never hide editing behind a hover.
- The character count shows only in the last 300. Over the limit, "Copy post" is off.
- **History** is grouped by day: who, when, and what they did in words, such as "Made the first line shorter". Moves and copies stand between the versions. Pressing a version opens it in the post's own card with the changes marked, and Restore takes the place of Copy. Pressing it again goes back. As in [Google Docs](https://support.google.com/docs/answer/190843).
- **Details** are rows, a label and its value. Pressing the day opens the calendar.
- **Delete post** is under "More" beside the topic, never a button on the page.
- History underlines added words and strikes out removed ones, so it works without colour.

**The bell** opens a short list under itself: who, the first two lines of what they said, and the post. A blue dot marks what is new. A question from Melos stands there too, until it is answered. Pressing a line opens that comment or post. No tabs, filters, "Mark as read" or archive, because a line leaves when it is dealt with.

**Comments** are one card for each, with its replies inside. Modelled on [Linear](https://linear.app/docs/comment-on-issues) and [Vercel](https://vercel.com/docs/comments/using-comments).

- Name and time on one line, the words under them. Nothing else, until you point at it.
- Melos shows its logo where a person shows their initials, here, in the bell and in History.
- Typing `@` in the author's own field offers `@melos`, right above it. Enter, Tab or a press takes it, Escape closes it. Melos reacts to the comment with 👀 while it works and ✅ when it changed the post. Words are only for what the author has to do. Undo stands under its reply.
- React, Done and "More" are small icons in the corner. They appear when you point at a comment or reach it with the keyboard, and are always there on touch. Change and Delete are under "More".
- All reactions on a comment share one soft pill with one count. It names the people when you point at it, and pressing it opens the five to choose from. No row of outlined pills, and no pill without a reaction.
- The field for a new comment stays at the bottom edge, on phones too, and the newest comment is right above it, as in the chat. Older ones load upwards, and finished ones are folded away at the top.
- Pressing a card marks its words in the post and opens the field for a reply inside it. There is no Reply button.

**The chat** opens beside the page, never instead of it. Your words are in a card on the right, and replies are plain text on the left. On a phone it fills the screen. You can send the next message before the last one is answered, and one that didn't get through says "Not sent" with "Try again". While it works, its thinking and its steps run in quiet grey text, and fold into one line, "Thought for 8 s", once the reply starts. What it changed is a small card under the reply, one for each change, with Undo where that works. The pages it read stand there as a short row of names, and nothing else about a search. The box says which post it is about. A dot on the button means it wrote and you haven't looked. If you scrolled up to read, nothing pulls you down.

**The Updates page** is a feed, newest first, grouped by day, in plain rows with thin lines. One row: the person, the feature, the time, the headline. Pressing it opens it in place, with the detail and what you can do with it. "Close updates" leads to the map, a page of its own: this one in the middle and the closest ones around it. A thicker line means closer, thin lines join those that are close to each other, and small dots are what comes after them. The next press walks there: that one moves to the middle, and those still close keep the place nearest to where they were. Pointing at one shows what it is close to and dims the rest. Long text scrolls inside the card, so it never covers what is around it. In a small or low window the same list stands under each other.

**Search and filters** of a page sit in its top bar, or on top of the list when the page has columns: one search field and one filter button (`FilterMenu`). Filters in use show as tags above the list, and pressing a tag removes it.

**Search from anywhere** opens with ⌘K, Ctrl K or Search at the top of the menu. It lists pages at once, and posts, updates and people from the third letter on: five of each, then "See all in" that page. Before you type, it shows what you opened last in this tab. It only finds and opens things. A page keeps its own search field, because that one narrows the list you are reading.

## One person to hundreds

A screen shows people, teams and filters only when there are enough of them to need it.

- Alone: no names, no filters, no comments tab.
- Many: the person's own first, then search and filters. Never a menu with hundreds of names.
- Only admins and owners see invites, role menus and removing. Everyone else sees the same page without them.

## Every state

| State   | Looks like                                                                                                                                                                                                 |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Empty   | What is missing and the next step. No picture                                                                                                                                                              |
| Loading | Grey shapes in the page's own layout and CSS classes, so nothing jumps. They follow the address: opening a post shows a post's shapes. Shapes stand for what everyone sees, not for buttons only some have |
| Error   | Beside what failed: "Unable to copy. Try again." Typed text is never lost                                                                                                                                  |
| Long    | Three times the usual text, wrapped or cut with the full text one press away                                                                                                                               |
| Many    | A thousand rows still open at once                                                                                                                                                                         |

Ask before deleting, removing or disconnecting. Name the thing, and repeat the verb on the button. Everything else has Undo instead of a question. A message at the edge of the screen appears only if the result can't be seen on the page.

## Widths

| Width        | What changes                                   |
| ------------ | ---------------------------------------------- |
| 1240 and up  | Menu, list, post and side together             |
| 1100 to 1240 | The side moves under the post                  |
| Under 1100   | The menu slides in                             |
| Under 900    | List and post become two pages                 |
| Under 560    | Buttons and fields that sat side by side stack |

Nothing is removed on a phone, and a page never scrolls sideways.

## Keyboard

| Key                       | Does                               |
| ------------------------- | ---------------------------------- |
| Tab, Shift Tab            | Through the page, in reading order |
| Up, Down                  | Through a list                     |
| Enter, Space              | Presses                            |
| Escape                    | Closes what opened last            |
| Cmd or Ctrl J             | Chat                               |
| Cmd or Ctrl B             | Menu                               |
| Cmd or Ctrl Z, with Shift | Undo and redo in the post          |

After an action the focus stays where it was. After a delete it goes to the next row.

## Movement

Movement explains a change and never decorates, except for [the m](#the-m-comes-to-life): colours 140 ms, the switch 150 ms, the menu on a phone 180 ms. With Reduce Motion on, all of it stops.

- Menus and dialogs come at once and leave with a short fade.
- Pages don't slide in or out.
- A comment from someone else fades in, and a new reaction grows into its place. What was there before doesn't move.

## Every press answers

- **Everything you can press changes when you point at it, and again when you press it.** It changes its colour, border or shadow, never its size or place. Only the page, tab or row you are on stays as it is when you point at it.
- **The answer is there within a tenth of a second.** Comments, replies and reactions show before the server has them. If one fails, the text is back in its field, with the reason under it. Deleting and marking as done wait for the server.
- **Nothing you read jumps.** When someone comments, or a field grows, what you look at stays where it is. Only your own new comment takes you to it.
- **Back brings you back.** A page you return to is where you left it, with the rows you had loaded.
- **An icon says its name** after half a second, or at once when you come from the one beside it. Escape hides it, and it also comes with the keyboard.

## Words

| Write                      | Not                         |
| -------------------------- | --------------------------- |
| Copy post                  | Export                      |
| Needs an answer            | Pending input               |
| Unable to copy. Try again. | Oops, something went wrong! |
| Delete post                | Are you sure? Yes / No      |

Sentence case, no exclamation marks, no long dashes. One name for one thing, from [Words We Use](/reference/glossary). Say what the person gets, not how it works inside.
