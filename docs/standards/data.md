---
description: 'Rules for models, queries, transactions and migrations in Melos.'
---

# Data

PostgreSQL 18 with pgvector, async SQLAlchemy 2 and Alembic. The tables are in [Data Model](/architecture/data-model).

## Transactions

**One request is one transaction.** Take `Session` in the router and pass it down. It commits after the route returns and before the answer is sent, and any error undoes everything.

The check of who is signed in is the one exception. It opens its own short transaction and closes it before the route starts, so a request never holds two connections. Requests that wait for a second one while holding the first can lock the whole site up.

**Everything else opens its own:**

```python
async with transaction() as session:
    post = await posts.get(session, organization_id, post_id)
```

Never call `commit()` or `rollback()`. The checker refuses it.

**Never wait for the outside with a transaction open.** A draft takes a minute. Holding a connection that long empties the pool, and the whole site stops.

```python
async with transaction() as session:
    brief = await gather_brief(session, organization_id, post_id)

text = await model.write(brief)

async with transaction() as session:
    await posts.save_version(session, organization_id, post_id, text, based_on=brief.version_id)
```

Things may have changed in between, which is why saving says which version it started from.

## Models

```python
class Comment(Timestamped, Base):
    __tablename__ = "comments"
    __table_args__ = (
        unique_in_organization("comments"),
        link_in_organization("comments", "post_id", "posts", ondelete="CASCADE"),
        Index("ix_comments_post_org_created_id", "post_id", "organization_id", "created_at", "id"),
    )

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"))
    post_id: Mapped[UUID]
    text: Mapped[str]
```

- `Timestamped` brings `id`, `created_at` and `updated_at`. The database makes the id, so never pass one.
- **Link inside an organization with `link_in_organization`.** It links on `organization_id` and the id together, so PostgreSQL refuses a comment whose post belongs to someone else. The table it points to needs `unique_in_organization`. A test refuses a link that leaves the organization out.
- Say `ondelete` on every foreign key, and think about someone leaving. Their updates and comments stay.
- **A foreign key to a row that Melos deletes needs an index that starts with it.** PostgreSQL doesn't add one, and without it each delete reads the whole table. When the index also serves a list, `organization_id` comes second: `("post_id", "organization_id", "created_at", "id")`. Keys to `organizations` and `users` need none for this. A test holds the rule.
- **Let the database hold the rules that must never break:** `NOT NULL`, `UNIQUE`, `CHECK`, foreign keys. Two requests at the same moment get past a check in Python.
- Don't load related rows by touching an attribute. Async SQLAlchemy fails there. Say what you need with `selectinload` or a join.

## Queries

- Only in `repository.py`, with `select()`, `insert()`, `update()`. Text SQL only for what SQLAlchemy can't say, and always with parameters.
- **Every query takes `organization_id` and filters on it,** also when it already has the row's id. Ids arrive from browsers, coding agents and models.
- Private data, which is chat, notes and voice samples, filters on `user_id` too.
- No query inside a loop. Fetch the list in one go.
- **To change a row that others may change too,** lock it first with `.with_for_update()`, always in the same order.
- **To count or add up,** do it in the statement: `count=Thing.count + 1`. If it can't be said there, lock the row first.
- **To add something that may be there,** use `insert(...).on_conflict_do_nothing()`, not a look first.

## Migrations

A migration has a number and says one thing: `0005_posts.py`.

```bash
cd backend
uv run alembic revision --autogenerate -m "posts"
```

1. Rename the file and set `revision` and `down_revision` to the numbers.
2. **Read all of it.** Autogenerate misses `CHECK` constraints, extensions and renames, and turns a rename into a drop.
3. Remove `downgrade()`. We only go forward. To undo something, write another migration.
4. Run it on an empty database, and on one with data.

- **Never edit one that is merged.** Someone already ran it.
- The new code must work while the old code still runs. Add a column in one release, and remove the old one in a later one.
- On a big table, add indexes with `CREATE INDEX CONCURRENTLY` inside `op.get_context().autocommit_block()`.

## Redis

Redis only carries [live updates](/architecture/live-updates). If deleting everything in it loses something, that something belongs in PostgreSQL. Every key has an expiry.
