# 11 Search and Close Updates

**Goal:** finding an update by its meaning, and for any update, the ones closest to it.

## Read first

- [Search and Close Updates](/architecture/search), all of it. It is the specification
- [pgvector](https://github.com/pgvector/pgvector) and [pgvector for Python](https://github.com/pgvector/pgvector-python)
- [FastEmbed](https://github.com/qdrant/fastembed)

## Build

1. **`clients/embeddings/`:** `embed_texts(texts)` and `embed_query(text)`, with one file for `local:` and one for `openai:`. The local model runs in a thread.
2. **Migration `0007_embeddings`:** `updates.embedding`, and `embedding_average` and `embedding_count` on `features` and `organizations`. Also which model made them, in a table with one row.
3. **`search.embed`,** a job in the `write` lane, added with each new update.
4. **`search/service.py`:** `find(session, member, ...)` as described, and `close_to(session, member, update_id)`.
5. **Search on the Updates page and in `search_updates`** now uses both ways.
6. **`GET O/updates/{update_id}/close`**, each with a score from 0 to 100.
7. **`python -m app.cli reembed`**, which can stop and go on.
8. The local model is downloaded **while the image is built,** and `FASTEMBED_CACHE_PATH` points at it. A server without internet must still start.

## Measure the limit

The 0.20 in Search was measured with another model. Do it again with the default one:

1. Take at least 200 real updates from our own work, across at least three features, one of them big.
2. For 30 of them, a person marks which others they would call close, without seeing the scores.
3. Try limits from 0.10 to 0.40. Pick the one where most of what is shown is right. A missing link hurts less than a wrong one.
4. Write the number, the date, the model and what you found in [Search](/architecture/search#close-updates). Don't put the real updates in the repo.

## Traps

- **Take the feature's name out before embedding,** in any case and with its plural. The search text keeps it.
- **The running average:** in the transaction that saves the vector, lock the organization's row and then the feature's, work out `average + (vector - average) / (count + 1)` in Python, and save both. Do the opposite when an update is deleted. The job can run twice, so do it only if `embedding` was still null.
- **Make every vector's length 1** before it goes into the average, or a long one counts more.
- **`embed()` gives a generator** of numpy arrays, and does nothing until you go through it.
- **Questions and texts aren't embedded the same way** by some models. Use `query_embed` for a question.
- **`VECTOR` without a size** takes any length, and comparing two lengths fails. That is why the model is remembered. If it doesn't match the setting, search by meaning is off, and `problems` tells admins to run `reembed`.
- **Below 30 updates in a feature,** use the organization's average. Below 30 in the organization, use none.
- **No vector index.** If it feels slow, measure and show the number first.

## Done when

- [ ] "that time the demo went wrong" finds an update that says "the demo crashed again".
- [ ] "handover.js" and a person's name are still found by words.
- [ ] Close updates of ten real ones look right to someone who knows the work. Paste them, if they may be public.
- [ ] No feature shows everything as close to everything.
- [ ] With 10,000 updates in one organization, `close` answers in under 300 ms. Paste the time.
- [ ] With the network off, a fresh container embeds a text.
- [ ] Nobody finds anything of another organization. Extend the test.
