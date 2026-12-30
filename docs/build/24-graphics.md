# 24 Graphics

**Goal:** a post can have a picture made from its own words, in a few fixed designs. The agent can make one, and look at any image.

::: warning Wait for an answer
How graphics are drawn is an [open question](/architecture/open-questions). What follows is the suggestion.
:::

## Read first

- `frontend/node_modules/next/dist/docs/app/api-reference/functions/image-response.md`
- [Images and Video](./15-media)

## Build

1. **Four templates:** a quote, a number, before and after, a short list. Each says which words it needs and how long they may be.
2. **`/internal/graphics`** in the frontend draws one as a PNG of 1080 by 1350.
3. **The maker** in the editor: pick one, change the words, see it, add it.
4. **`make_graphic`:** the backend asks the frontend over the private network and saves it as `media`, with its words in `source`, so it can be changed later.
5. **`look_at_image`:** gives an image to a model that can see.
6. The organization's `colour` and `logo_media_id`, in a migration and in Settings.
7. **`FRONTEND_URL`** in both compose files.

## Traps

- **Only flexbox** and part of CSS work, the whole thing may be 500 KB with its fonts, and the fonts must be `ttf`, `otf` or `woff`. That is from the page above.
- **`/internal` must not be reachable from outside.** The proxy already refuses it. The browser calls the same drawing code through a signed-in route.
- **Letters the font doesn't have,** such as Hindi or an emoji, come out as boxes. Decide what to support, and say so when a word can't be drawn.
- **Long words** must shrink or wrap, never run out of the picture. Try the longest that is allowed.
- **Not every model can see.** Offer `look_at_image` only if `check-model` says yes, and ask it that.
- **An image can hold written orders,** like a page can.
- **The words of a graphic** go through the same checks as the post.

## Done when

- [ ] All four, with short, normal and the longest words. Put the pictures in the pull request.
- [ ] The preview and the saved picture are the same.
- [ ] "Make a graphic with the number" picks the right template and a number that is in the updates.
- [ ] `/internal/graphics` from outside is a 404.
- [ ] Change a saved one's words a week later.
