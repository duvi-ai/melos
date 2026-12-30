# 14 The Write Page

**Goal:** the page people spend their time on: their posts, the editor, and Details, Comments and History beside it.

This is the biggest screen, so it came in three pull requests.

## Read first

- [Design](/standards/design), all of it
- [Versions](/architecture/posts#versions), [When two changes meet](/architecture/posts#when-two-changes-meet), [Comments](/architecture/posts#comments)

## Build

1. **The list:** your posts by week, with day, topic and status. Teammates' posts are one press away. "New post" at the top. All posts, with search and Deleted, behind it.
2. **The editor:** the topic, "Edit text" and "Done", undo and redo, "Copy post".
   - Saves shortly after a pause, and says "Saved".
   - The character count in the last 300.
   - On `POST_CHANGED`, both versions side by side, and the person picks or joins them.
3. **After copying:** "I've posted it". Not a pop-up, only the button that comes next.
4. **Details:** the day, with a way to move it, the reason for the day, and the updates it was written from.
5. **Comments:** on the post or on selected words, replies, reactions, Done, and the finished ones folded away. Pressing one marks its words. Change and delete your own. It looks as [Design](/standards/design#the-pages) says. Deleting one with replies asks first and says how many go with it.
6. **History:** every version and event, what changed, Restore.
7. **Someone else's post:** the same page, to read and comment.
8. **The welcome:** keep the `Melos` that `/write?welcome` shows once, right after setup.
9. **[The bell](/architecture/live-updates#the-bell)** in the sidebar, and `O/bell`. Where the sidebar is folded away, it is in the header, so its count can always be seen.

## Traps

- **Use a plain `textarea`** that grows, with `useAutosize`. A LinkedIn post is plain text, so a rich editor adds weight and nothing else. Marks for comments show while reading, where the text is ordinary HTML, and pressing a comment leaves editing first. Never fake them with a layer behind the field. Move to [Tiptap](https://tiptap.dev) only when LinkedIn officially has bold, or when marks are needed while typing.
- **The browser's own undo** breaks as soon as code sets the value. Keep a list of texts, one for each pause, for this sitting. After that, History does it.
- **Saves must not overtake each other.** One at a time, always with the newest text. `useSaves` does that, and Copy, "I've posted it" and Delete wait in the same line. Each answer brings a new `updated_at` for `based_on`, so send it back exactly as it came: a JavaScript `Date` drops the last three digits, and the next save is refused.
- **Leaving with unsaved text:** save when the page is hidden, with `fetch(..., { keepalive: true })`. `beforeunload` doesn't run on phones.
- **A live signal about your own save** must not put the old text back while you type. Never replace text in a field that has the focus. Show a quiet note instead.
- **Copying needs a real press** in Safari. Call `navigator.clipboard.writeText` in the handler, before any `await`.
- **Finding the quote** in the text: once, the nearest of several, or none, as in [Posts](/architecture/posts#comments).
- **An input method** for Hindi or Japanese sends keys while composing. Don't save or react to Enter then. `isSendKey` shows how.
- **What changed** is worked out by word, not by letter. Underline and strike out, so colour isn't needed.

## Done when

- [ ] Write a post, reload, and nothing is missing. Close the tab right after typing, and it is still there.
- [ ] The same post in two tabs, typing in both: nothing is lost, and it is clear what happened.
- [ ] Paste a copied post into LinkedIn's box, without posting it. The line breaks are the same.
- [ ] Two people reply and react at once, and both see all of it without reloading. A half typed reply is still there.
- [ ] A comment on words that then change, change back, and appear twice.
- [ ] Undo and redo, by button and by key.
- [ ] All of it on a real phone, with its own keyboard open.
- [ ] Screenshots: writing, comments, history, someone else's post, an empty week, two versions side by side. Both widths, light and dark.
