# 18 The Chat

**Goal:** the panel at the side of every page works, word by word, and never ends.

## Read first

- `frontend/features/chat`. The frame is there: dock, panel, turn, composer
- [Live Updates](/architecture/live-updates), for the `reply` signal
- "The chat" in [Design](/standards/design#the-pages)

## Build

1. **The thread:** messages, older ones as you scroll up, days between them.
2. **Sending:** the message shows at once. If saving fails, it stays in the box.
3. **The reply** as it is written, in every open tab.
4. **What it is doing:** one quiet line, such as "Looking through updates". It comes from the tool's name.
5. **What it did:** a small card for each action, with a link to what changed. Undo comes in task 19.
6. **"Unable to reply. Try again."** beside the message.
7. **The open post** goes along with each message, and the box says which one: "About: Call handover".
8. **A dot on the chat button** when it wrote and you haven't looked.

## Traps

- **Stay at the bottom only if the person is there.** If they scrolled up to read, don't pull them down. `ThreadScroll` does this.
- **Loading older messages** must not move what is on screen.
- **A second tab in the middle of a reply** asks for the words so far, then listens. Between the two, words can go missing or come twice. Number the pieces.
- **The finished message replaces the streamed one** without a flicker. They need the same key.
- **Markdown that isn't finished yet,** such as half a link, must not jump around.
- **Screen readers** should hear the finished reply, not each word.
- **Links in a reply** come from a model. Only `http` and `https`, opened in a new tab with `rel="noopener noreferrer"`.
- **The panel is in the layout,** so going to another page must not close it or stop a reply.

## Done when

- [ ] Write, and see the reply grow in two tabs at once.
- [ ] Close the tab in the middle and open it again. It is all there.
- [ ] 500 messages scroll smoothly, and older ones load without a jump.
- [ ] Switching pages in the middle of a reply changes nothing.
- [ ] On a real phone, the box stays above the keyboard.
- [ ] Screenshots: empty, writing, an action, an error. Both widths, light and dark.
