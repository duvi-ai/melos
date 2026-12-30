# 12 The Map of Close Updates

**Goal:** open an update, see the ones closest to it around it, press one, and walk on through months of work.

## Read first

- [Design](/standards/design), "The pages" and "Movement"
- The open update from task 09

## Build

1. **The feed reads in place.** Pressing a row opens it: the detail, "8 close updates", "Write a post" or the post it is already in, and for your own a way to delete it. One row is open at a time. There is no drawer.
2. **One search field and one filter button** in the top bar. The filters in use stand above the feed, and pressing one removes it.
3. **The map is a page of its own,** at `/updates?open=<id>`: this update in the middle, up to eight around it, newest first and clockwise from the top right, with a line to each. The closer, the thicker and stronger the line.
4. Each one shows the person, the headline and the day. Pointing at it or moving the focus to it brings its line forward and fades the others.
5. Pressing one makes it the middle, and the others glide to their new places.
6. **The way back:** the arrow and the browser's Back go one step back. "Updates" goes straight to the feed, to the same place with the same row open.
7. "in a post" when an update is in one, and "Open post" instead of "Write a post".
8. **One list for everyone.** The map is that list with places given by CSS. In a small or low window it stays a list, with a short bar for closeness.

It is at most nine things and eight lines, so it needs SVG and CSS and no library.

## Traps

- **Work out the places, don't simulate them.** Each count from one to eight has its own places, in `views/updates/model/map-layout.ts`. The same update looks the same every time.
- **Long headlines** are why most maps look bad. Two lines and then cut, with the full text when it is the middle.
- **Colour alone says nothing.** Closeness is thickness, and a screen reader hears it in words.
- **Zero, one and two close ones** need their own look. With none, say "Nothing close to this yet" and show no empty circle.
- **Movement:** only `transform` and `opacity`, under 200 ms, none with Reduce Motion.
- **A circle of eight doesn't fit everywhere.** The container decides by its width and its height, so a low window gets the list too.
- **The next one loads** while the old one stays. No flash of grey.

## Done when

- [x] Starting at one update, someone gets to one from three months earlier by pressing, and back with the browser's Back.
- [x] It works with the arrow keys and Enter, and a screen reader hears the headline, the person and how close it is.
- [x] Screenshots with 0, 1, 3 and 8 close ones, at both widths, light and dark, with the longest headline allowed.
