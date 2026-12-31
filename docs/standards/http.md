---
description: 'How routes, schemas, answers, errors and paging look in the Melos API.'
---

# HTTP

## Addresses

- Nouns in the plural, lower case, with dashes: `/organizations/{organization_id}/posts/{post_id}`.
- Everything of an organization starts with `/organizations/{organization_id}`.
- An action that isn't a plain change ends in a verb: `POST .../posts/{post_id}/restore`.
- `GET` reads, `POST` creates or acts, `PATCH` changes some fields, `DELETE` removes. A `GET` never changes anything.

Every route is in [Routes](/reference/routes). Need another? Ask, then add it there.

## Schemas

```python
class CommentIn(Body):
    text: Annotated[str, Field(min_length=1, max_length=400)]
    quote: Annotated[str, Field(max_length=160)] | None = None


class CommentOut(Out):
    id: UUID
    author: PersonOut
    text: str
    created_at: datetime
```

- **In:** extend `Body`. It refuses unknown fields and trims spaces. Set a length on every string and a limit on every list, from [Limits](/reference/limits).
- **Names, titles and addresses** are a `Line`, which refuses line breaks. One in the subject of an email would stop it from being sent. Text in a query is a `Text`.
- **Out:** extend `Out`. List the fields one by one. Never return a model, or a column added later leaks.
- **Post text is the exception to trimming:** its line breaks and spaces are the person's.
- Fields are `snake_case`, in the API and in the frontend's types.
- Times are ISO 8601 in UTC. A day is `2027-01-05`, with no time.
- In a `PATCH`, a missing field stays as it is and `null` clears it. Use `body.model_dump(exclude_unset=True)`.

## Answers

```json
{ "data": { "id": "..." } }
```

Every route returns `Data[...]`. Creating something is a 201. Nothing to say is a 204 with no body. The request's id is in the `x-request-id` header.

## Errors

```json
{
  "error": {
    "code": "POST_CHANGED",
    "message": "This post changed while you were editing",
    "rid": "..."
  }
}
```

```python
raise AppError("POST_CHANGED", "This post changed while you were editing", 409)
```

| Status | When                                                  |
| ------ | ----------------------------------------------------- |
| 401    | Not signed in, or the session ended                   |
| 403    | In this organization, but this role may not           |
| 404    | Not there, or in an organization this person isn't in |
| 409    | It clashes with how things are now                    |
| 422    | The input doesn't fit its schema. FastAPI does this   |
| 503    | Something we need isn't answering                     |

- **The code is for the frontend, the message is for people.** List a new code in [Errors](/reference/errors).
- **Raise it in the service.** Any error undoes the whole request.
- **Never swallow one.** `except Exception` needs a log line and a reason. Anything unexpected becomes a 500 that says nothing about the inside, with the cause in the log.
- Answering 404 for another organization means nobody can learn that something exists there.

## Who is asking

| Dependency            | Gives                                                          | Refuses with |
| --------------------- | -------------------------------------------------------------- | ------------ |
| `CurrentUser`         | The signed-in person                                           | 401          |
| `CurrentMember`       | The person in the organization of the address, with their role | 404          |
| `require(Role.ADMIN)` | The same, with at least this role                              | 403          |

A route about an organization takes `CurrentMember`, and passes `member.organization_id` on, never the id from the address or the body. Who may edit one certain post is a rule, so it lives in the service.

## Paging

Every list that can grow pages the same way.

- **Asks with** `offset_id`, the id of the last item so far, and `limit`, 1 to 100, 25 if missing. Filters sit beside them, and a filter with several values repeats: `feature_id=a&feature_id=b`.
- **Answers with** the list under its own name, never `items`:

```json
{ "data": { "updates": [], "has_more": true, "next_offset_id": "..." } }
```

- **The service** looks up `offset_id` in the same organization, or the same post for its comments and history, and hands that row on as `cursor`. The filters stay out of it: a post whose state changes while someone scrolls still says where the page ended. Not found is `CURSOR_NOT_FOUND`, 404, never a silent first page. `check_cursor` and `cut_page` in `paging.py` do this part for every list.
- **The repository** orders by its key and then `id`, both descending, takes what comes after the cursor, and asks for `limit + 1`. The extra row says whether there is more.

```python
statement = select(Update).where(Update.organization_id == organization_id)
if cursor:
    statement = statement.where(
        tuple_(Update.created_at, Update.id) < tuple_(cursor.created_at, cursor.id)
    )
statement = statement.order_by(Update.created_at.desc(), Update.id.desc()).limit(limit + 1)
```

Page numbers would skip or repeat items when new ones arrive. Search by meaning returns only its best matches, so it doesn't page. Neither does a range of days, which is limited by its length, nor teams, a person's own connections, notes and voice samples, which people add by hand or have a small limit.
