# 12 The Map of Close Updates

**Goal:** open an update, see the ones closest to it around it, press one, and walk on through months of work.

## Read first

- [Design](/standards/design), "The pages" and "Movement"
- The open update from task 09

## Build

1. **The map** in the open update: this one in the middle, up to eight around it, a line to each. The closer, the shorter and stronger the line.
2. Each one shows the person, the headline and the day. Pointing at it or moving the focus to it brings its line forward.
3. Pressing one makes it the middle, and the others arrange themselves around it.
4. **The way back:** a short trail of what you opened, and the browser's Back works.
5. "Written about in ..." when an update is in a post. This comes alive with task 13.
6. **The same as a list,** under it on a phone, and always there for screen readers.

Draw it with SVG and CSS. It is at most nine things and eight lines, so it needs no library.

## Traps

- **Work out the places, don't simulate them.** Spread them evenly on a circle, sorted by day, clockwise. The same update must look the same every time.
- **Long headlines** are why most maps look bad. Two lines and then cut, with the full text when it is the middle.
- **Colour alone says nothing.** Closeness is length and thickness.
- **Zero, one and two close ones** need their own look. With none, say "Nothing close to this yet" and show no empty circle.
- **Movement:** only `transform` and `opacity`, under 200 ms, none with Reduce Motion.
- **At 390px a circle of eight doesn't fit.** Show the list with short lines of closeness instead.
- **The next one loads** while the old one stays. No flash of grey.

## Done when

- [ ] Starting at one update, someone gets to one from three months earlier by pressing, and back with the browser's Back.
- [ ] It works with the arrow keys and Enter, and a screen reader hears the headline, the person and how close it is.
- [ ] Screenshots with 0, 1, 3 and 8 close ones, at both widths, light and dark, with the longest headline allowed.
