import asyncio
import sys

from app.auth import service as auth
from app.database import engine, transaction
from app.jobs import service as jobs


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


async def create_owner(email: str) -> int:
    try:
        async with transaction() as session:
            url = await auth.create_owner_link(session, email)
    finally:
        await engine.dispose()

    sys.stdout.write(f"{url}\n")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["jobs"]:
        return asyncio.run(show_jobs())
    if len(argv) == 2 and argv[0] == "create-owner":
        return asyncio.run(create_owner(argv[1]))
    sys.stderr.write("Usage: python -m app.cli <jobs | create-owner EMAIL>\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
