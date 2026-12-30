# Limits

Every number in one place. In code, each is a constant with a name, next to what uses it. The ones without a source are our choice. Changing one is a small pull request.

## Text

| What                                                         | Most                                                                                        |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------- |
| Post                                                         | 3,000 characters, [LinkedIn's limit](https://www.linkedin.com/help/linkedin/answer/a528176) |
| Update: headline, detail                                     | 160, 600                                                                                    |
| Feature's name                                               | 60                                                                                          |
| Topic, angle, reason for a day                               | 80, 200, 200                                                                                |
| Comment, quoted words                                        | 400, 160                                                                                    |
| Note                                                         | 280                                                                                         |
| Chat message                                                 | 4,000                                                                                       |
| Voice sample                                                 | 3,000 each, 5 in total                                                                      |
| About you                                                    | 1,000                                                                                       |
| Writing rules, facts of a launch                             | 2,000, 4,000                                                                                |
| Names of people, organizations, teams, connections, launches | 80                                                                                          |
| Banned words, private words                                  | 100 each, 60 characters a word                                                              |

A post may be saved while it is too long, up to 10,000 characters, so nobody loses text. It can't be marked as posted.

**How a post is counted.** LinkedIn doesn't say what one character is, and [Buffer](https://developers.buffer.com/guides/character-limits.md) and [others](https://contentin.io/blog/linkedin-post-character-limit/) disagree. We count UTF-16 units, like JavaScript's `length`, so most emoji are 2. That is the stricter way: what fits here fits either way. Nobody has tried it in LinkedIn's own box yet.

## Files

| What        | Most                                    |
| ----------- | --------------------------------------- |
| In one post | 20 images, or one video, or one graphic |
| Image       | 10 MB. PNG, JPEG, WebP                  |
| Video       | 200 MB. MP4                             |

## Time

| What                                    | How long                                                    |
| --------------------------------------- | ----------------------------------------------------------- |
| Sign-in link, invite                    | 15 minutes, 7 days                                          |
| Session                                 | 30 days                                                     |
| Row of a sign-in link                   | 1 day. `auth.clean` deletes it, and sessions that ended     |
| OAuth code, access token, refresh token | 1 minute, 1 hour, 90 days                                   |
| Hold on a job, renewed every            | 2 minutes, 30 seconds                                       |
| Done jobs, `model_calls`                | 30 days, 1 year. `jobs.clean` and `agent.clean` delete them |
| One sitting of typing                   | Until 5 quiet minutes                                       |
| Before a changed post is embedded again | 1 quiet minute                                              |
| A range of days in the list of posts    | 6 weeks                                                     |
| The same update sent again              | Ignored for 24 hours                                        |
| Stopping a worker                       | 1 minute to finish                                          |
| One call to a model, for a draft        | 2 minutes, 5 minutes                                        |
| Looking things up for one reply         | 2 minutes. Then it must answer                              |
| One tool                                | 30 seconds                                                  |
| The words so far of a reply             | 10 minutes, in Redis                                        |

## Amounts

| What                                                                | How many                                                              |
| ------------------------------------------------------------------- | --------------------------------------------------------------------- |
| A page of a list                                                    | 25 if not said, 100 at most                                           |
| Close updates                                                       | 8, at most 3 from one person                                          |
| Results of a `look_up` or search                                    | 20                                                                    |
| Rounds in one run of the agent                                      | 12. `AGENT_MAX_ROUNDS` changes it, 1 to 50                            |
| What a model must be able to read                                   | 32,000 tokens                                                         |
| Chat it reads word for word                                         | Half of what is left after its answer, 200,000 tokens at most         |
| Kept word for word after a summary                                  | A quarter of that                                                     |
| Summary of the older chat                                           | Another quarter, 12,000 tokens at most                                |
| Answer of one tool                                                  | A tenth of what the model can read, 12,000 tokens at most             |
| One older message found by `look_up`                                | 1,000 characters                                                      |
| Open comments the agent sees                                        | 20                                                                    |
| Messages it sends without being asked                               | 1 a day                                                               |
| Tries of a failing job, in `now`                                    | 5, 2                                                                  |
| Sign-in links for one address                                       | 5 an hour                                                             |
| Replies under one comment                                           | 100                                                                   |
| Notes of one person, because the agent reads all of them every time | 100                                                                   |
| People in one launch                                                | 8                                                                     |
| What a model may write in one call, for a draft                     | 8,000 tokens, 16,000, thinking included                               |
| What a model in Ollama gets to read and write                       | 32,768 tokens, or less if it can't. `MODEL_CONTEXT_TOKENS` changes it |
| How long Ollama gets to describe a model                            | 10 seconds                                                            |
