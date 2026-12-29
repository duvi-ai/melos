# 03 Organizations and People

**Goal:** organizations with members, roles, teams and invites, and nobody can see into another one.

## Read first

- [Who can see what, and do what](/architecture/product#who-can-see-what)
- [Keeping organizations apart](/standards/security#keeping-organizations-apart)
- [The one that guards every route](/standards/testing#the-one-that-guards-every-route)
- [Paging](/standards/http#paging)

## Build

1. **Migration `0004_organizations`:** `organizations` with `name`, `time_zone`, `writing_rules` and `private_words`. `memberships` with `role`, `team_id`, `job_title` and `bell_opened_at`. `teams`, `invites`, and the foreign key of `jobs`. Later tasks add the other columns when they need them.
2. **`organizations/`:** the routes under "Organization and people", and `POST /organizations`. `GET /me` now has the organizations, with role and job. `PATCH O/members/{user_id}` lets people change their own `job_title`.
3. **`Role`** with an order, `CurrentMember` and `require(role)` in `organizations/dependencies.py`.
4. **Invites:** `mail.invite` in `organizations/tasks.py`. `POST /invites/accept` needs no session: the token came to that address, so it proves it. It makes the person if they are new, adds the membership, and gives a session for the invited address. It lives here and calls `auth/` and `users/`.
5. **Leaving and removing** in one service function: the membership goes, waiting jobs of that person in that organization are deleted. Everything private hangs on the membership and goes with it. See [Data Model](/architecture/data-model#shared-by-every-table).
6. **`create-owner`** now also makes the organization.
7. **`tests/test_organizations.py`**

## The rules for roles

| Who   | May change            | To           |
| ----- | --------------------- | ------------ |
| Admin | Members and leads     | Member, lead |
| Owner | Anyone but themselves | Anything     |

Nobody changes their own role. There is always one owner.

## Traps

- **"At least one owner" breaks with two at once.** Two owners who remove each other at the same moment both see two owners. Lock the organization's row with `FOR UPDATE` before counting.
- **404, not 403, for another organization.** 403 is only for a role inside your own.
- **An admin can't make an admin,** not even through an invite. Check the invite's role like a change of role.
- **Leaving your only organization ends your sessions.**
- **Deleting an organization** deletes everything in it, through foreign keys. Try it on one with data. Ask for its name in the request.
- **An invite sent twice** replaces the first one's token. It doesn't make a second row.

## Done when

`tests/test_organizations.py`:

- [ ] Goes through every route, as in [Testing](/standards/testing#the-one-that-guards-every-route): every path with `{organization_id}`, called by someone from another organization, is a 404.
- [ ] Every rule in the table above, and the last owner, with two requests at once.
- [ ] An invite can't be accepted twice or after 7 days, and always signs in its own address, whoever was signed in before.
- [ ] A removed person's next request is a 404 if they are in another organization, and a 401 if this was their last.

By hand:

- [ ] `create-owner`, invite `kabir@example.com`, accept it from Mailpit's email, make them a lead, remove them. Show the requests and answers.
- [ ] 60 members page correctly with `limit=25`, with no one missing or twice.
