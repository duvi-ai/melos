from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.search.models import EmbeddingModel


async def get_model_everywhere(session: AsyncSession) -> str | None:
    return await session.scalar(select(EmbeddingModel.name))


async def hold_model_everywhere(session: AsyncSession, name: str) -> str | None:
    await session.execute(insert(EmbeddingModel).values(name=name).on_conflict_do_nothing())
    return await session.scalar(select(EmbeddingModel.name).with_for_update(read=True))


async def change_model_everywhere(session: AsyncSession, name: str) -> bool:
    result = await session.execute(
        insert(EmbeddingModel)
        .values(name=name)
        .on_conflict_do_update(
            index_elements=["only_row"],
            set_={"name": name},
            where=EmbeddingModel.name != name,
        )
        .returning(EmbeddingModel.name)
    )
    return result.scalar_one_or_none() is not None
