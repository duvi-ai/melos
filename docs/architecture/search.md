# Search and Close Updates

One search answers three questions: what the agent looks up, what a person types into a search field, and which updates are close to this one. All of it is PostgreSQL.

## Three ways to find something

| Way               | Good at                        | Example                                                        |
| ----------------- | ------------------------------ | -------------------------------------------------------------- |
| A normal query    | People, features, dates, state | "What is planned next week?"                                   |
| Full-text search  | Names and exact words          | "call handover"                                                |
| Search by meaning | The same thing in other words  | "that time the demo went wrong" finds "the demo crashed again" |

The last two run together. Their results are merged by [Reciprocal Rank Fusion](https://github.com/pgvector/pgvector#hybrid-search): an item's score is the sum of `1 / (60 + rank)` over the lists it appears in. No tuning, and no need to compare two different kinds of score.

## Who may find what

`search/service.py` is the only way in, and it takes the person, not just the organization.

| Source         | Searched for                                         |
| -------------- | ---------------------------------------------------- |
| Updates, posts | The whole organization                               |
| Chat, notes    | That person only. The query filters on `user_id` too |

## Embeddings

- `clients/embeddings.py` turns text into a vector. `EMBEDDING_MODEL` picks the model. The default runs on the server's own CPU with [FastEmbed](https://github.com/qdrant/fastembed), because not every AI provider sells embeddings and a new install should need only one key.
- Columns are `VECTOR` with no size, so another model can be chosen later. After changing it, `python -m app.cli reembed` makes every vector again. Until then, search by meaning is off, because vectors from two models can't be compared.
- **No vector index.** pgvector compares exactly by default, ["which provides perfect recall"](https://github.com/pgvector/pgvector). One organization has thousands of items, not millions. Add an index only when a real one is measured to be slow.
- A new row is saved without its vector. A job adds it a moment later. Full-text search finds the row meanwhile.

## Close updates

Opening an update shows up to eight others that are close to it, so a person can walk through months of work. The agent uses the same list with `look_up(close_to=...)`.

Comparing the raw vectors does not work. We tried it on 414 updates, 378 of them about one feature: they were all "close", because they all said "handover". What works is to take away what the feature's updates have in common, and compare what is left.

1. **Remove the feature's name** from the text before embedding it.
2. **Subtract the feature's average vector,** for each update the average of its own feature. With fewer than 30 updates in the feature, take the organization's average instead. With fewer than 30 in the organization, subtract nothing.
3. **Compare meaning** by cosine between what is left. Take the best 50.
4. **Compare rare words** among those 50, in Python. A word counts more the fewer updates use it.
5. **Blend:** `0.7 * meaning + 0.3 * words`.
6. **Keep** those scoring at least 0.20, at most 3 from one person, at most 8 in total.

Step 1 happens once, before the vector is made. Steps 2 and 3 happen in the query:

```sql
SELECT u.id, 1 - ((u.embedding - base.vector) <=> :opened) AS meaning
FROM updates u
JOIN features f ON f.id = u.feature_id
JOIN organizations o ON o.id = u.organization_id
CROSS JOIN LATERAL (
  SELECT CASE WHEN f.embedding_count >= 30 THEN f.embedding_average ELSE o.embedding_average END AS vector
) base
WHERE u.organization_id = :organization_id AND u.id <> :id AND u.embedding IS NOT NULL
ORDER BY (u.embedding - base.vector) <=> :opened
LIMIT 50
```

`:opened` is the opened update's vector with its own average already taken away. pgvector can subtract vectors but not divide one by a number, which is why the average is stored and not a sum.

::: warning Measure the 0.20 again
It was measured with `all-MiniLM-L12-v2` on example data. Another model gives other numbers. [Task 11](/build/11-search) says how to measure it.
:::

## Too close to a teammate's post

The draft check uses plain cosine on the whole text of posts from the last 30 days. Here the shared subject is part of what matters. The limit is measured in [task 19](/build/19-drafting).
