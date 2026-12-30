# 16 Profile, Voice and Notes

**Goal:** what the agent needs to know about a person, on one page they control.

## Read first

- [What it sees](/architecture/agent#what-it-sees)
- "Settings pages" in [Design](/standards/design#the-pages)

## Build

1. **Migration `0012_profiles`:** `about`, `banned_words` and `writes_posts` on `memberships`, and `voice_samples`, `notes`.
2. **`profiles/`** and **`notes/`,** with their routes.
3. **Profile**, as one settings page:
   - **About you:** name, job, time zone, about, and "Write posts for me".
   - **How you sound:** up to five things you wrote, pasted, and words you never use.
   - **What Melos remembers:** the notes. Add, change, delete.
   - **No days, limits or reminders to set.** The agent [decides when and how often](/architecture/agent#how-often), and a wish such as "not on Fridays" is a note.
4. **Settings** gets the organization's writing rules and private words.
5. **Leaving** deletes all of it.
6. `tests/test_private.py`.

## Traps

- **Voice samples are the strongest thing we have** for sounding like someone. Say it in one line, and make pasting one easy. A LinkedIn post copied from the page brings "see more" and counts along, so clean nothing and show it as pasted.
- **"Write posts for me" off** is a normal choice. Then the person sends updates, and the agent plans nothing.
- **The job can't be empty.** The app takes an empty one as someone who hasn't set up yet, and shows the welcome page.
- **Notes are private.** An admin's route to them must not exist. The test asks for them as an admin.
- **Two notes that say the same** come later from the agent. Don't build anything for that here.
- **Time zones** come from the browser the first time and can be changed. Only accept names Python's `zoneinfo` knows.

## Done when

`tests/test_private.py`:

- [x] Another member, an admin and an owner each get nothing of a person's notes and voice samples, by any route.
- [x] They are gone from the database after the person leaves.

By hand:

- [x] Everything on the page saves by itself, survives a reload, and shows an error beside the field that failed.
- [x] Screenshots, empty and full, at both widths, light and dark.
