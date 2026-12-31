from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.agent.runs import launching
from app.agent.runs.launching import Candidate, Part
from app.database import transaction
from app.launches import service_parts
from app.oauth.models import Connection
from app.organizations import repository as orgs_repo
from app.organizations import service as orgs
from app.organizations.models import Role
from app.updates import service as updates
from app.users import service as users

TODAY = datetime.now(UTC).date()
MONDAY = TODAY + timedelta(days=14 - TODAY.weekday())


async def _finish_work(organization_id: UUID, user_id: UUID) -> UUID:
    async with transaction() as session:
        connection = Connection(organization_id=organization_id, user_id=user_id, name="Laptop")
        session.add(connection)
        await session.flush()
        sent, _ = await updates.send(session, connection, feature="Calls", headline="Handover")
        return sent.id


async def test_the_parts_are_checked_before_anyone_gets_one() -> None:
    async with transaction() as session:
        people = [
            await users.create_if_missing(session, f"parts-{uuid4().hex[:8]}@example.com")
            for _ in range(2)
        ]
        made, _ = await orgs.create_organization(session, people[0], name="Parts")
        await orgs_repo.add_membership(session, made.id, people[1].id, role=Role.MEMBER)
        organization_id, user_ids = made.id, [person.id for person in people]
    ids = [await _finish_work(organization_id, user_id) for user_id in user_ids]
    async with transaction() as session:
        rows = await updates.list_by_ids(session, organization_id, ids)
    tuesday = MONDAY + timedelta(days=1)
    candidates = [Candidate(row[2].id, row[2].name, "", [MONDAY, tuesday], [row]) for row in rows]

    def part(person: int, topic: str, day: date = MONDAY, update_id: UUID | None = None) -> Part:
        used = [update_id or ids[person - 1 if person <= len(ids) else 0]]
        return Part(person=person, topic=topic, angle="", day=day, update_ids=used)

    good = [part(1, "Why we built it"), part(2, "What support asked for")]
    assert launching.find_problems(good, candidates, set()) == []
    assert launching.find_problems([], candidates, set()) == []
    for wrong, words in (
        ([part(3, "Who")], "no person 3"),
        ([part(1, "One"), part(1, "Two", tuesday)], "more than 1"),
        ([part(1, "Same"), part(2, "same ")], "same topic"),
        ([part(1, "Taken")], "same topic"),
        ([part(1, "x" * 81)], "one line"),
        ([part(1, "Late", MONDAY + timedelta(days=30))], "not a free day"),
        ([part(1, "Theirs", update_id=ids[1])], "own updates"),
    ):
        found = launching.find_problems(wrong, candidates, {"taken"})
        assert any(words in problem for problem in found), (words, found)

    alone = [part(1, "One"), part(1, "Two", tuesday)]
    assert launching.find_problems(alone, candidates[:1], set()) == []
    assert launching.find_problems([part(1, "One"), part(1, "Two")], candidates[:1], set())


@pytest.mark.parametrize("weekday", range(7))
def test_working_days_go_there_and_back(weekday: int) -> None:
    first = MONDAY + timedelta(days=weekday)
    for count in range(1, 8):
        day = service_parts.add_working_days(first, count)
        assert day.weekday() < service_parts.SATURDAY
        assert service_parts.count_working_days(first, day) == count
