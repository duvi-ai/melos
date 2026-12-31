# 21 Planning

**Goal:** the agent notices finished work, picks a day, writes, and says so in one message. Or says nothing.

## Read first

- [What wakes it](/architecture/agent#what-wakes-it), [How it picks a day](/architecture/agent#how-it-picks-a-day)
- [Jobs by the clock](/architecture/jobs#jobs-by-the-clock)

## Build

1. **The `plan` tool:** book and move, with its checks.
2. **Four wakes,** in `agent/wakes.py`, started from `agent/tasks.py`:

   | Job              | Added by                                                       | First, in code                              |
   | ---------------- | -------------------------------------------------------------- | ------------------------------------------- |
   | `agent.new_work` | A new update, 30 minutes later. Each further one moves it back | Are there updates of theirs in no post?     |
   | `agent.nearby`   | A post booked or moved near theirs, on the same feature        | Is it within 2 days, and is theirs movable? |
   | `agent.morning`  | The clock, 08:00                                               | Is today's or tomorrow's post not ready?    |
   | `agent.weekly`   | The clock, Monday 09:00                                        | Do they write posts?                        |

3. **The quiet rule,** in code: at most one message a day that wasn't asked for. What is left over waits for the next message.
4. **[How often](/architecture/agent#how-often):** the context says how many drafts wait unused and when the person last posted. `planning.md` says what to do with it. There is no setting.
5. **`planning.md`,** with the four questions and good and bad reasons for a day.
6. **Undo** for booking and moving.
7. **Drafts are written** as soon as a post is planned with enough to say.

## Traps

- **"Moves it back" is one row that changes,** not a new job for each update. Use `push_back` from task 01 with the `once_key` `new_work:<organization>:<user>`, and register the kind with `repeats=True`, so the key is free again once it runs. But never push it later than 2 hours after the first update, or a busy day never gets a plan.
- **Two agents that move away from each other** could go on forever. Only the agent of the post that was booked later moves, and only once for each pair.
- **Clocks change.** 08:00 can be missing or come twice when summer time starts and ends. Work out the next time with `zoneinfo`, and put the day in the `once_key`, not the hour.
- **Silence is a right answer.** The prompt must say so, or the model always finds something to say. Give it a way to end with nothing.
- **Never move a post** with `edited_at` set, unless the person asked in this very message. The tool checks. The prompt alone won't do.
- **A new organization** with 300 old updates must not get 300 plans. Look only at the last two weeks.
- **People with "Write posts for me" off** are never woken, so nothing is spent on them.
- **Holidays:** the model knows the big ones, and the organization's rules can name more. Ask it to give the reason in words the person can check. Don't add a holiday service.
- **Counted at once:** two wakes at the same moment could both think they are the first message today. They share the `lock_key`, so check inside the job.

## Done when

With a real model and real updates. Move `run_at` by hand rather than wait:

- [x] Ten updates in an hour give one wake and one message.
- [x] Work finished on 22 December for customers in Europe is planned for January, with a reason a person can check.
- [x] A fix nobody outside would care about gives no post and no message.
- [x] Two people finish parts of one feature on the same day. Their posts end up apart, with different angles.
- [x] A post someone edited is never moved.
- [x] Three problems in one morning give one message.
- [x] "Write posts for me" off: no wake, no plan, no message, and no call to a model.
- [x] Four drafts wait unused: it plans no fifth, and says why once.
- [x] A note says "not on Fridays" or "one a week is enough", and the plan follows it.
- [x] A person in Tokyo and one in Lisbon each get theirs at 08:00. Show the rows.
- [ ] Two weeks of it for three people: list every message it sent, and ask each person which ones they'd rather not have had.
