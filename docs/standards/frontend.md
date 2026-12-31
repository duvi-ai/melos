---
description: 'How the Melos website is built: layers, shared parts, reading, changing and live updates.'
---

# Frontend

Next.js 16 App Router, React 19, TypeScript and CSS Modules. No other styling, state or component library.

::: tip Read the docs that match
This version is newer than most models know. Its own docs come with the package, in `frontend/node_modules/next/dist/docs/`.
:::

## Layers

`app` → `views` → `widgets` → `features` → `entities` → `shared`. Each imports only from the ones after it, through `index.ts`, `server.ts` or `client.ts`. ESLint checks it. Two features never import each other. The view puts them together.

## What is already here

Look here before you build anything.

| In `shared/ui` | Has                                                                                                                                                                                                  |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `action/`      | `Button`, `IconButton`, `LinkButton`, `ConfirmButton`, `CopyButton`, `PanelButton`, `ActionMenu`, `RowMenu`, `Segmented`                                                                             |
| `brand/`       | `Melos`, the living m of sign-in and setup, and `MelosFace`, the small one that stands where a person has initials, and says with its eyes and mouth that it is busy or stuck                        |
| `data/`        | `Row`, `OpenRow`, `PressRow`, `DataTable`, `TableCaption`, `TableSkeletonRows`, `ListMore`, `SearchField`, `SearchEmpty`, `Avatar`, `Thumbnail`, `DateTime`, `DayDivider`, `Markdown`, `CodeSnippet` |
| `field/`       | `Field`, `Input`, `Textarea`, `Select`, `Switch`, `WordsInput`, `DayPicker`                                                                                                                          |
| `form/`        | `Form`, `FormField`, `FormError`, `SubmitButton`, and the ones that save by themselves: `SavedInput`, `SavedTextarea`, `SavedWords`, `TimeZoneRow`                                                   |
| `layout/`      | `SettingsSection` and its rows and cards, `Panel`, `Tabs`, `ThreadScroll`, `WorkspaceHeader`, `EmptyState`                                                                                           |
| `overlay/`     | `Modal`, `Drawer`, `ConfirmDialog`, `FormDialog`, `OverlayPresence`                                                                                                                                  |
| `status/`      | `Badge`, `Count`, `Callout`, `Dots`, `NoValue`, `Skeleton`, `SkeletonText`, `SkeletonControl`, `Spinner`, `Thinking`                                                                                 |

| Elsewhere                | Has                                                                                                                                                                                                                                                                                                                                     |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `shared/lib`             | `useWrite`, `useReportError`, `useAutosave`, `useSaves`, `useRequest`, `useCursorPage`, `useWhenVisible`, `useAutosize`, `useFileDrop`, `useModifierKey`, `useAnchored`, `useSteadyScroll`, `serial`, `diffWords`, `byDay`, `isPlainPress`, days and weeks, the clock and time zone, `format`, `safeNext`, `isUuid`, `pushSearchParams` |
| `shared/api`             | `apiFetch` and `openEvents` for the browser, `fetchBackend` for the server, `toResult` and `unpack` for Server Actions, `cursorQuery`                                                                                                                                                                                                   |
| `shared/session`         | `fetchAsPerson`, `readSession`, `writeSession`, `clearSession`                                                                                                                                                                                                                                                                          |
| `widgets/app-shell`      | `AppShell`, `SiteHeader`, `PageBody`, `OrganizationSwitcher`, the sidebar and its keys                                                                                                                                                                                                                                                  |
| `widgets/error-reports`  | `ErrorReports`, which starts Sentry in the browser if the server uses it                                                                                                                                                                                                                                                                |
| `widgets/auth-shell`     | `AuthShell` and `StatusBadge` for sign-in and setup pages                                                                                                                                                                                                                                                                               |
| `features/agent-connect` | `ConnectDialog`, how to connect each coding agent                                                                                                                                                                                                                                                                                       |
| `features/chat`          | `ChatDock`, `ChatPanel`, `ChatTurn`, `Composer`: the chat at the side of every page                                                                                                                                                                                                                                                     |

If something is nearly right, change it for everyone or ask. Don't copy it.

## Reading

The page's first data is read on the server, so it arrives finished:

```tsx
export async function UpdatesPage() {
  const first = await readUpdates();
  return <UpdatesFeed first={first} />;
}
```

`readUpdates` lives in `entities/update/api/`, starts with `import 'server-only'`, and uses `fetchAsPerson`, which adds the session's token. Two reads that don't need each other run together with `Promise.all`.

The page and the layout both call `readCurrent()` for the person and their organization. It asks the backend once per request.

Every page has a `loading.tsx` with its real title and layout. The browser has it before the press, so the page opens at once and fills in after. Without one, the old page stays until the server answers. A page that reads nothing exports itself there.

Next keeps the last pages you opened, hidden, so Back finds them as they were. Three things follow:

- **Each page scrolls by itself,** inside `PageBody`. A scroll that pages share would be lost.
- **A popover closes when its page hides.** `useAnchored` does it. A dialog that leads to another page calls `onClose` first, or Back finds it still open.
- **Someone who isn't signed in is sent away in `proxy.ts`,** before a page starts. A redirect inside a page comes too late to be a real one. A new page inside the app goes in its list.

The list then keeps going in the browser with `useCursorPage`, and `ListMore` loads the next page when it scrolls into view.

## Opening something inside a page

A server can be 300 ms away, so opening a post, an update or a tab is not a navigation. The address changes, the page stays, and it asks only for what it doesn't have yet.

- **A link stays a link.** `InPageLink` puts its address in the browser with `pushState`, so Back, reload and "open in a new tab" work. The page reads the address with `useSearchParams`. `Tabs` uses it.
- **The server fills the first one.** After that, `useOpenedPosts` keeps what was opened, loads a post when you point at it, and loads it again if a signal came in meanwhile. The old one stays on screen until the new one is there.
- **Never `router.push` for a change inside a page.** Filters and search are the exception, because the server answers them.

## Changing

```tsx
const { pending, error, run } = useWrite();

await run(
  () =>
    apiFetch(`/organizations/${organizationId}/posts/${post.id}`, {
      method: 'DELETE',
    }),
  'Unable to delete this post. Try again.',
);
```

- `useWrite` stops double presses, shows the error, and refreshes the page's data.
- The error stays beside the button that failed. Give a message of its own to a code people can do something about, such as `POST_CHANGED`.
- A field that saves by itself is a `SavedInput`, `SavedTextarea` or `SavedWords`. They save in order, keep the text when it fails, and never replace what someone is typing.
- Never show something as saved before it is. A comment, a reply or a reaction may show early, through `showEarly`, because it goes away again and gives the text back when it fails.
- Server Actions get new ids in every build, so a tab from before an update can't call them. `useRequest` loads the new version when that happens. Call an action through it, or pass what it throws to `reloadIfUpdated`.

## The browser and the token

Everything goes to `/api/backend/...` on the same site. The route there adds the token from the cookie. Never pass a token to a client component, and never add a second route to the backend. Signing in is the one exception, because it writes the cookie.

## Live updates

`LiveUpdates` in the app shell holds the one connection. A page listens with `useSignal(kind, handle)`, and the list it belongs to calls `revalidate()`. Nothing polls. A long feed that people read downwards, such as Updates, loads only its newest page, and shows how many are waiting until the person is back at the top. When the connection comes back, `LiveUpdates` loads the page again, because signals were missed. A page that opens while Melos is working on it, such as a new launch, starts to listen and then loads once more, because the first signal may have come before that. A new kind goes into `KINDS` and into the table in [Live Updates](/architecture/live-updates).

## Styles

- One `Name.module.css` beside `Name.tsx`.
- Every colour, font, radius, duration and gap comes from a token: `var(--space-4)`, never `1rem`. Only the size of one part, such as an icon or a column, or a nudge smaller than `--space-1`, may be plain in its own file. `npm run check:tokens` checks that the tokens you use exist and that the colours have enough contrast. The rest is read in review.
- Sizes in `rem`, so text size settings work.
- Everything you can press has a `:hover` and an `:active` look. [Every press answers](./design#every-press-answers)
- A short label for an icon is `data-hint`, never `title`. `Hints` in the root layout shows it.
- Animate only `transform`, `opacity` and colour, with the motion tokens.

## TypeScript

- No `any`, no `!`, and no `as` to get past an error.
- The type of what the API returns lives in `entities/<thing>/model/`, with the API's own `snake_case` names.
- `'use client'` as low in the tree as it goes.
- An effect is for something outside React. What can be worked out while rendering isn't state.

## Accessibility

- A real `button` for an action and a real `a` for a link.
- Every field has a label. Every icon button has a name.
- Everything works with the keyboard, in the order it is read, with a ring that can be seen.
- Dialogs hold the focus and give it back. The kit does this.
- New messages and finished work are announced with `aria-live="polite"`.

More in [Design](./design).

## Things that bite

- **Read the token after `#` in the browser,** then remove it from the address with `history.replaceState`.
- **A cookie can't be written while a page renders,** only in a Server Action or a route handler. An ended session is cleared in one of those.
- **Hide what a role can't do, and still let the backend refuse it.** Hiding isn't permission.
- **A role that changed while the page is open** gives a 403. Show it beside the button.
- **The live signal has only an id.** Call `revalidate()`, which loads the first page. Ten signals in a second are one request. `coalesce` does that.
- **Work out the places, don't simulate them.** Each count from one to eight has its own places, in `views/updates/model/map-layout.ts`. The same update looks the same every time.
- **A circle of eight doesn't fit everywhere.** The container decides by its width and its height, so a low window gets the list too.
