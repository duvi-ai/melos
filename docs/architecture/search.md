---
description: 'How Melos finds updates by words and meaning with PostgreSQL and pgvector.'
---

# Search and Close Updates

One search answers three questions: what the agent looks up, what a person types into a search field, and which updates are close to this one. All of it is PostgreSQL.

## Three ways to find something

| Way               | Good at                        | Example                                                        |
| ----------------- | ------------------------------ | -------------------------------------------------------------- |
| A normal query    | People, features, dates, state | "What is planned next week?"                                   |
| Full-text search  | Names and exact words          | "call handover"                                                |
| Search by meaning | The same thing in other words  | "that time the demo went wrong" finds "the demo crashed again" |

The last two run together. Their results are merged by [Reciprocal Rank Fusion](https://github.com/pgvector/pgvector#hybrid-search): an item's score is the sum of `1 / (60 + rank)` over the lists it appears in. No tuning, and no need to compare two different kinds of score. [Supabase searches its own docs](https://github.com/supabase/supabase/blob/master/supabase/migrations/20250714120000_hybrid_search.sql) the same way.

Each list is at most 50 long, and a search answers with the best 20, best first. The filters for feature, person and days apply to both lists.

**The closest is not always close.** Something is always nearest, so without a limit "banana bread recipe" would find 20 updates about billing. An update needs a cosine of at least 0.60 to count. We measured that with the default model on 609 real updates in December 2026: useful answers scored 0.62 and more, and questions about nothing in there stayed below 0.59, apart from random letters at 0.61. Posts use the same limit, which nobody has measured for them. Other models score differently, so for them there is no limit until someone measures one.

**The question is embedded before a database connection is taken,** because with OpenAI that is a call to the outside. If it fails, the search goes on with words only.

## Who may find what

`search/service.py` is the only way in. Each domain ranks its own rows, and `search/` puts the lists together. For chat it also takes the person.

Search from anywhere (⌘K) has no route of its own. The browser asks the lists of posts, updates and people at the same time, so each keeps its own rules about who sees what. If one fails, the others still show.

| Source         | Searched for                                         |
| -------------- | ---------------------------------------------------- |
| Updates, posts | The whole organization                               |
| Chat           | That person only. The query filters on `user_id` too |

## Embeddings

- `clients/embeddings/` turns text into a vector, with one file for each provider. `EMBEDDING_MODEL` picks the model, and `EMBEDDING_BASE_URL` another server that speaks like OpenAI. The default runs on the server's own CPU with [FastEmbed](https://github.com/qdrant/fastembed), because not every AI provider sells embeddings and a new install should need only one key.
- Columns are `VECTOR` with no size, so another model can be chosen later. After changing it, `python -m app.cli reembed` makes every vector again. Until then, search by meaning is off, because vectors from two models can't be compared.
- **No vector index.** pgvector compares exactly by default, ["which provides perfect recall"](https://github.com/pgvector/pgvector). One organization has thousands of items, not millions. Add an index only when a real one is measured to be slow.
- A new row is saved without its vector. A job adds it a moment later. Full-text search finds the row meanwhile.
- **A post changes while it is written,** so its vector is made after one quiet minute. It belongs to one text: saving another removes it, and a vector that arrives late for an older text is thrown away.

## Close updates

Opening an update shows up to eight others that are close to it, so a person can walk through months of work.

Comparing the raw vectors does not work. We tried it on 414 updates, 378 of them about one feature: they were all "close", because they all said "handover". What works is to take away what the feature's updates have in common, and compare what is left.

1. **Remove the feature's name** from the text before embedding it.
2. **Subtract the feature's average vector,** for each update the average of its own feature. With fewer than 30 updates in the feature, take the organization's average instead. With fewer than 30 in the organization, subtract nothing.
3. **Compare meaning** by cosine between what is left. Take the best 50.
4. **Compare rare words** of the headlines among those 50, in Python. A word counts more the fewer updates use it. PostgreSQL gives the words, without their endings and without "the" and "of".
5. **Blend:** `0.7 * meaning + 0.3 * words`.
6. **Keep** those scoring at least 0.30, at most 3 from one person, at most 8 in total.

The same six steps then run once more for those eight, in one query. It says which of them are close to each other, and gives each up to two more that are not on the page yet. With 20,000 updates the first query takes about 30 ms and the second 180 ms.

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

**Where 0.30 comes from.** On 30 December 2026 we took 609 real updates of ours in nine features, the biggest with 227, and the default model `BAAI/bge-small-en-v1.5`. For 30 of them, the best eight were shuffled with two random ones and marked as close or not, without seeing the scores. An AI agent did the marking, so a person who knows the work should still check it.

| Limit | Shown | Of those, right | Of all right ones, kept | Updates with none |
| ----- | ----- | --------------- | ----------------------- | ----------------- |
| 0.20  | 189   | 43%             | 92%                     | 1 of 30           |
| 0.25  | 115   | 58%             | 75%                     | 2 of 30           |
| 0.30  | 66    | 73%             | 54%                     | 4 of 30           |
| 0.35  | 36    | 94%             | 38%                     | 11 of 30          |

A missing link hurts less than a wrong one, and at 0.35 a third of them would have none. Another model gives other numbers, so measure again after changing the default.

## Too close to a teammate's post

The draft check uses plain cosine on the whole text of posts from the last 30 days. Here the shared subject is part of what matters. The limit is 0.85 with the default model.

**Where 0.85 comes from.** On 31 December 2026 we wrote 24 short posts about eight events: for each event the same story by two people, and a different part of the same feature.

| Pairs                          | How many | Lowest | Highest |
| ------------------------------ | -------- | ------ | ------- |
| The same story                 | 8        | 0.82   | 0.95    |
| Another part of the same thing | 16       | 0.65   | 0.81    |
| Different things               | 252      | 0.38   | 0.69    |

At 0.85, seven of the eight are found and nothing else is. The posts were made up, so look again once there are real ones. With another model this check is off, because its numbers mean something else.

**It asks, and never blocks.** Two parts of one launch, written for two people from different updates, came out at 0.85 and 0.89 later, although they told different stories. So a post over the limit is written once more, and then stays ready with a question beside it.

## Things that bite

- **Two updates with a new feature's name at the same moment** must give one feature. `ON CONFLICT DO UPDATE SET updated_at` does it in one statement: it keeps the first name, and moves the feature to the top of the list.
- **The first spelling of a name wins.** "call Handover" finds "Call handover" and doesn't rename it.
- **The same update again within 24 hours** gives back the first row. Take a lock for the person first, `pg_advisory_xact_lock(hashtextextended(...))`, or two at once both save.
- **The name of a feature isn't in the generated column,** because that can only use its own row. Search finds the features with a matching name first, and then takes their updates. An `OR` across the two tables could use no index.
- **`websearch_to_tsquery`,** not `to_tsquery`, for what people type. The other one fails on a stray bracket.
- **Use the `simple` configuration beside `english`.** `english` alone drops small words and bends names.
- **A day begins at midnight in the organization's time zone.** Work out both ends in Python with `ZoneInfo`. PostgreSQL has its own list of time zones, and some names we allow aren't in it.
- **The running average:** in the transaction that saves the vector, lock the organization's row and then the feature's, work out `average + (vector - average) / (count + 1)` in Python, and save both. Do the opposite when an update is deleted. The job can run twice, so do it only if `embedding` was still null.
- **Make every vector's length 1** before it goes into the average, or a long one counts more.
- **`embed()` gives a generator** of numpy arrays, and does nothing until you go through it.
- **Questions and texts aren't embedded the same way** by some models. Use `query_embed` for a question.
