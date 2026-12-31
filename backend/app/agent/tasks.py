import logging
from uuid import UUID

from app.agent import service as agent
from app.agent.runs import drafts, launching, mentions, reply, summary, wakes
from app.agent.tools import Work
from app.chat.service import chat
from app.comments.service_requests import ASK_KIND
from app.database import AsyncSession, transaction
from app.jobs.models import Job
from app.jobs.registry import Lane, handles
from app.launches import service as launches
from app.posts.service.posts import BOOKED_KIND, DRAFT_KIND
from app.updates.service import NEW_WORK_KIND

logger = logging.getLogger(__name__)


async def _tell_failed(session: AsyncSession, job: Job) -> None:
    if job.organization_id is not None and job.user_id is not None:
        message_id = UUID(str(job.payload["message_id"]))
        await chat.tell_failed(session, job.organization_id, job.user_id, message_id)


@handles(chat.REPLY_KIND, lane=Lane.NOW, on_stop=_tell_failed)
async def reply_in_chat(job: Job) -> None:
    if job.organization_id is None or job.user_id is None or job.held_by is None:
        return
    work = Work(job.organization_id, job.user_id, job.id)
    await reply.answer(work, UUID(str(job.payload["message_id"])), job.held_by)


async def _tell_not_done(session: AsyncSession, job: Job) -> None:
    if job.organization_id is not None and job.user_id is not None:
        work = Work(job.organization_id, job.user_id, job.id)
        await mentions.give_up(session, work, UUID(job.payload["comment_id"]))


@handles(ASK_KIND, lane=Lane.NOW, on_stop=_tell_not_done)
async def answer_comment(job: Job) -> None:
    if job.organization_id is None or job.user_id is None or job.held_by is None:
        return
    work = Work(job.organization_id, job.user_id, job.id)
    await mentions.answer(work, UUID(job.payload["comment_id"]), job.held_by)


async def _tell_not_written(session: AsyncSession, job: Job) -> None:
    if job.organization_id is not None and job.user_id is not None:
        work = Work(job.organization_id, job.user_id, job.id)
        await drafts.give_up(session, work, UUID(job.payload["post_id"]))


@handles(DRAFT_KIND, lane=Lane.WRITE, on_stop=_tell_not_written)
async def write_draft(job: Job) -> None:
    if job.organization_id is None or job.user_id is None or job.held_by is None:
        return
    work = Work(job.organization_id, job.user_id, job.id)
    post_id = UUID(job.payload["post_id"])
    await drafts.write(work, post_id, job.held_by, answered=job.payload["answered"])


async def _tell_launch(session: AsyncSession, job: Job) -> None:
    if job.organization_id is not None:
        launches.tell(session, job.organization_id, UUID(job.payload["launch_id"]))


@handles(launches.PLAN_KIND, lane=Lane.PLAN, on_stop=_tell_launch, on_wait=_tell_launch)
async def plan_launch(job: Job) -> None:
    if job.organization_id is None or job.user_id is None or job.held_by is None:
        return
    work = Work(job.organization_id, job.user_id, job.id)
    await launching.plan(work, UUID(job.payload["launch_id"]), job.held_by)


async def _wake(job: Job, find: wakes.FindReason) -> None:
    if job.organization_id is None or job.user_id is None or job.held_by is None:
        return
    work = Work(job.organization_id, job.user_id, job.id, is_woken=True)
    await wakes.wake(work, job.held_by, find)


@handles(NEW_WORK_KIND, lane=Lane.PLAN, repeats=True)
async def look_at_new_work(job: Job) -> None:
    await _wake(job, wakes.find_new_work)


@handles("agent.morning", lane=Lane.PLAN, find_due=wakes.find_mornings_due)
async def check_the_morning(job: Job) -> None:
    await _wake(job, wakes.find_morning)


@handles("agent.weekly", lane=Lane.PLAN, find_due=wakes.find_weeks_due)
async def plan_the_weeks(job: Job) -> None:
    await _wake(job, wakes.find_weekly)


@handles(BOOKED_KIND, lane=Lane.PLAN)
async def look_for_posts_near(job: Job) -> None:
    if job.organization_id is not None:
        async with transaction() as session:
            await wakes.add_nearby(session, job.organization_id, UUID(job.payload["post_id"]))


@handles("agent.nearby", lane=Lane.PLAN)
async def make_room(job: Job) -> None:
    post_id, other_id = UUID(job.payload["post_id"]), UUID(job.payload["other_id"])
    await _wake(job, wakes.find_nearby(post_id, other_id))


@handles(summary.SUMMARIZE_KIND, lane=Lane.PLAN, repeats=True)
async def summarize_chat(job: Job) -> None:
    if job.organization_id is not None and job.user_id is not None:
        await summary.fold_older(job.organization_id, job.user_id)


@handles("agent.clean", lane=Lane.PLAN, daily=True)
async def clean_model_calls(job: Job) -> None:
    async with transaction() as session:
        await agent.clean(session)
    logger.info("model calls cleaned job_id=%s", job.id)
