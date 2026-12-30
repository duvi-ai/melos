import asyncio
import sys

from pydantic import ValidationError

from app.auth.schemas import LinkRequestIn
from app.database import engine, transaction
from app.jobs import service as jobs
from app.organizations import service as orgs
from app.organizations.schemas import OrganizationCreateIn


async def show_jobs() -> int:
    try:
        async with transaction() as session:
            active = await jobs.list_active(session)
    finally:
        await engine.dispose()

    if not active:
        sys.stdout.write("No waiting, running or stopped jobs.\n")
        return 0

    for job in active:
        line = (
            f"{job.state:<8} {job.lane:<5} {job.kind:<24} "
            f"attempts={job.attempts} run_at={job.run_at.isoformat()} id={job.id}"
        )
        if job.error:
            line += f" error={job.error}"
        sys.stdout.write(line + "\n")
    return 0


async def create_owner(email: str, organization: str) -> int:
    try:
        owner = LinkRequestIn(email=email)
        created = OrganizationCreateIn(name=organization)
    except ValidationError as error:
        sys.stderr.write("".join(f"{found['msg']}\n" for found in error.errors()))
        return 2

    try:
        async with transaction() as session:
            url = await orgs.create_owner_with_org(session, owner.email, created.name)
    finally:
        await engine.dispose()

    sys.stdout.write(f"{url}\n")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["jobs"]:
        return asyncio.run(show_jobs())
    if len(argv) == 3 and argv[0] == "create-owner":
        return asyncio.run(create_owner(argv[1], argv[2]))
    sys.stderr.write("Usage: python -m app.cli <jobs | create-owner EMAIL ORGANIZATION>\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
