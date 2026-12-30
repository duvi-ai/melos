# 25 Launches

**Goal:** one announcement, told by several people, each from their own side.

## Read first

- [Launches](/architecture/posts#launches)
- The rows for launches in [Routes](/reference/routes#you-and-your-agent)

## Build

1. **Migration `0013_launches`:** `launches`, `launch_people`, `posts.launch_id`.
2. **`launches/`:** add, change, delete, people, suggestions.
3. **Suggestions:** who has updates close to the launch's facts, with [search](/architecture/search). At most 8.
4. **`agent.angles`:** one model call that gives each person a different part. It is checked: everyone has one, and no two are the same.
5. **Each part** becomes a post through the normal way, and then a normal draft run that also gets the facts.
6. **The page:** the launches, and inside one the facts, the people, their part, day and status.
7. **`launches.md`,** the skill.

## Traps

- **The facts are the limit.** The fresh reader gets them too, and marks every claim beyond them.
- **When the facts change,** only posts with `edited_at` empty are written again. For the others, their author gets a message, which counts as the one of the day.
- **Someone's post is never replaced.** If the day is taken, another free day that week, and if there is none, say so.
- **Whoever runs the launch** may change someone's part and day, not the text. That is a different right from being the author, so check it in its own place.
- **Someone leaves in the middle.** Their part is open again.
- **One person alone** can have a launch too: two posts on different days.
- **"The same angle"** is found with the measure from task 19.

## Done when

- [ ] A launch with four people gives four posts that don't repeat each other. Paste them.
- [ ] Change a fact. The untouched ones are new, the edited one stayed, and its author knows.
- [ ] Take one person out, before and after they edited.
- [ ] A member can't add one, and someone who runs one can't edit a text.
- [ ] Screenshots of the page and the form. Both widths, light and dark.
