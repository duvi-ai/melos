# 06 Features and Updates

**Goal:** an update can be saved, listed, filtered, searched by words and deleted. There is no way to send one from outside yet. That is the next task.

## Read first

- [Work](/architecture/data-model#work) in the data model, [Three tools](/architecture/mcp#three-tools)
- [`send_update`](/reference/tools#send-update)
- PostgreSQL on [full-text search](https://www.postgresql.org/docs/current/textsearch-controls.html) and [generated columns](https://www.postgresql.org/docs/current/ddl-generated-columns.html)

## Build

1. **Migration `0005_updates`:** `connections` (in `oauth/`), `features`, `updates`, without the embedding columns. `search` is generated from the headline (weight A) and the detail (B), with a GIN index.
2. **`features/service.py`:** `find_or_create(session, organization_id, name)`, by `name_key`.
3. **`updates/service.py`:** `send(session, connection, feature, headline, detail)`, `list_page(...)`, `get(...)`, `delete(...)`.
4. **The routes** for features and updates, but not `/close`.
5. **Signal** `update`.
6. **Leaving:** updates stay, with the person's name.

## Traps

- **Two updates with a new feature's name at the same moment** must give one feature. `ON CONFLICT DO UPDATE SET updated_at` does it in one statement: it keeps the first name, and moves the feature to the top of the list.
- **The first spelling of a name wins.** "call Handover" finds "Call handover" and doesn't rename it.
- **The same update again within 24 hours** gives back the first row. Take a lock for the person first, `pg_advisory_xact_lock(hashtextextended(...))`, or two at once both save.
- **The name of a feature isn't in the generated column,** because that can only use its own row. Search finds the features with a matching name first, and then takes their updates. An `OR` across the two tables could use no index.
- **`websearch_to_tsquery`,** not `to_tsquery`, for what people type. The other one fails on a stray bracket.
- **Use the `simple` configuration beside `english`.** `english` alone drops small words and bends names.
- **Someone who left** has no membership, and their name must still show. Join `users`.

- **A day begins at midnight in the organization's time zone.** Work out both ends in Python with `ZoneInfo`. PostgreSQL has its own list of time zones, and some names we allow aren't in it.

## Done when

By hand, with a Python shell in the container that calls the service. There is no other way in yet, and it gets no temporary route.

- [ ] Send the same update twice: one row. With ten calls at once: one row.
- [ ] Search finds "handover" in a headline and in a feature's name, and `call (` doesn't fail.
- [ ] Filters by feature, person and days, alone and together, and paging with 60 updates.
- [ ] Only the sender can delete one. Anyone else gets `FORBIDDEN`.
- [ ] `EXPLAIN` of the list shows an index, not a scan of the whole table. Paste it.
