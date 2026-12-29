# 21 The Calendar

**Goal:** see at a glance who posts what, and when.

## Read first

- [One person to hundreds](/standards/design#one-person-to-hundreds)
- `shared/lib/calendar.ts` and `date-range.ts`

## Build

1. **A week:** a column for each day, and the posts in it with the person, the topic and the status. This week first, with next, back and Today.
2. **On a phone,** a list by day.
3. **Press a post** to open it. Your own can be moved: drag it, or "Move to" in its menu.
4. **An empty day** of yours has "New post".
5. **Filters** for team and person, only when there are enough people. They and the week live in the address.
6. **Changes arrive by themselves.**

## Traps

- **Dragging isn't enough.** The menu does the same, for the keyboard, phones and everyone who can't drag.
- **A moved post** shows in its new place only after it is saved, and goes back with a reason if it fails.
- **Dates are dates.** `new Date('2027-01-05')` is midnight in UTC, which is 4 January in New York. Use the functions in `shared/lib/calendar.ts`.
- **40 posts in one day** must not make the page endless. Show the first ones and a count that opens the rest.
- **What isn't yours can't be moved,** and doesn't look as if it could.
- **Moving a ready post into the past** isn't allowed. Don't offer it.

## Done when

- [ ] Move a post by mouse, by keyboard and on a phone. The others see it at once.
- [ ] With 200 people and 300 posts in a week, it opens fast and can be read. Say how long it took.
- [ ] Right in a browser set to New York and one set to Tokyo.
- [ ] Screenshots: an empty week, a normal one, a full one. Both widths, light and dark.
