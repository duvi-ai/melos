# frontend/AGENTS.md

Next.js 16 App Router, React 19, TypeScript, CSS Modules. The rules in the root `AGENTS.md` apply here too. The long versions are `docs/standards/frontend.md` and `docs/standards/design.md`.

## The layers

A layer imports only from the ones below it. ESLint refuses anything else.

| Folder      | Holds                                                               |
| ----------- | ------------------------------------------------------------------- |
| `app/`      | Routes, layouts and `app/api`. No logic, no styling                 |
| `views/`    | One folder per page                                                 |
| `widgets/`  | Large pieces used on several pages: `app-shell`, `auth-shell`       |
| `features/` | One thing a person does: `chat`, later `edit-post`, `connect-agent` |
| `entities/` | The things themselves: `post`, `update`, `person`                   |
| `shared/`   | `ui`, `lib`, `api`, `session`, `config`. Knows nothing about Melos  |

Import a folder through its `index.ts`, `server.ts` or `client.ts`, never a file inside it.

## Rules

- **Use the kit.** `shared/ui` already has buttons, menus, fields, dialogs, drawers, tables, settings rows, skeletons and more. `docs/standards/frontend.md` lists them. Never build a second one.
- **Use the tokens.** No raw colour, font, radius, spacing or duration in a CSS file. Only the size of one part may be a plain `rem`. `npm run check:tokens` checks that the tokens exist and have enough contrast.
- **The browser never holds a backend token.** It calls `/api/backend/...` through `apiFetch`, and the server adds the token from an httpOnly cookie.
- **Read on the server, change in the browser.** Pages load their first data in a server component. Buttons use `useWrite`.
- **Live updates are server-sent events** through `openEvents`. Never poll.
- **Every list pages** with `useCursorPage` and loads more on scroll.
- **Every screen has its empty, loading and error state,** and loading is a skeleton of the final shape.
- **Check at 1440px and 390px,** in light and dark, with the keyboard only.
- **Match the mockup.** `docs/standards/design.md` says how a screen looks and behaves. Do not add buttons, notes or badges it does not have.

## Commands, from `frontend/`

| Task   | Command                |
| ------ | ---------------------- |
| Lint   | `npm run lint`         |
| Types  | `npm run typecheck`    |
| Tokens | `npm run check:tokens` |
| Build  | `npm run build`        |

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
