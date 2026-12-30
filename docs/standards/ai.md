# AI

Rules for everything that talks to a model. How the agent works is in [The Agent](/architecture/agent).

## Calling a model

- **Only `clients/model/` and `clients/embeddings/` know LangChain.** The rest of the code uses our own small types.
- **One file for each provider,** named after it. Something only Claude has, such as the marker for its prompt cache, stays in Claude's file. [Clients](./structure#a-client)
- **Never write a model's name into the code.** It comes from `MODEL`.
- **Everything calls a model through `agent/service.py`,** with a purpose. The purpose sets the limits, and every call leaves a row.
- **`Rules` hold only what never changes.** What rarely changes goes into the first message after them, and what is new each time goes last, so the beginning can be reused. [The order](/architecture/agent#what-it-sees)
- **Within one run, only add to the end,** and keep the list of tools the same. A changed beginning is read and paid for again, and Claude refuses it.
- **Work out sizes from the model,** with `read_room`. Never write down how much a model can read.
- **Turn the library's retries off** with `max_retries=0`. [The queue retries](/architecture/jobs#when-a-job-fails).
- Every call for a person has a timeout, a limit on its output, and a row in `model_calls`.
- **Never call a model with a transaction open.** [Data](./data#transactions)

## What comes back is input from outside

- **Check it like a request.** Structured answers go through a Pydantic schema. If it doesn't fit, ask once more and say what was wrong. Then stop.
- **An id from a model may be invented.** Look it up in the person's organization.
- **The model never says who it is working for.** The user and organization come from the job. No tool has a `user_id` input.
- **A limit the model must keep is checked in code.** "At most 3,000 characters" in a prompt is a wish.

## Tools

```python
class MovePost(Body):
    post_id: Annotated[UUID, Field(description="The post to move")]
    day: Annotated[date, Field(description="The new day, such as 2027-01-06")]
    reason: Annotated[str, Field(max_length=200, description="Why this day, in one sentence")]
```

- One file per tool: its input, its description, and one call to a service.
- **The description is a prompt.** Say what it does, when to use it and when not to.
- **An error is an instruction.** Not "Invalid input", but "`find` is in the post twice. Include more words around it." The same goes for finding nothing: say which limits were on and what to try next.
- **Answer short.** Return what helps the next step, with ids. Not whole rows, and at most 20 items.
- Tool names and descriptions are prompts too, so changing one needs a try with a real model.

## Prompts and skills

- They are Markdown files in `agent/prompts/` and `agent/skills/`, never text inside Python.
- Write to a person who is good at this and new here. Say what to do rather than what not to do, with the reason, and show a few different examples rather than ten rules.
- **What rarely changes comes first,** and nothing that changes each time, such as the time or a name, goes above it. That is what the cheaper price for a repeated beginning depends on.
- Text from people, updates or the web goes inside a marked block that names its source.
- No names of real people or companies in an example.

## Proving a change

A prompt can't be proven by reading it, and we don't test it with a fake model.

1. Run the change with a real model on at least five real cases, among them the one that made you change it.
2. Put the before and after in the pull request, with the model's name.
3. Say what got worse. Something usually does.

Never use a real customer's text for this in a public pull request.

## Cost

- Pass the model as little as it needs. More text costs more and is [read less well](https://www.trychroma.com/research/context-rot).
- Code decides whether there is anything to do before a model is called. The morning check calls none on a good day.
