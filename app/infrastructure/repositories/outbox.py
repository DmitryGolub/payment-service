from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.outbox import OutboxORM
from app.infrastructure.mappers.outbox import outbox_to_message, outbox_to_orm
from app.infrastructure.outbox.message import OutboxMessage


class SqlAlchemyOutboxRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, message: OutboxMessage) -> None:
        self._session.add(outbox_to_orm(message))

    async def fetch_unpublished(self, limit: int) -> list[OutboxMessage]:
        rows = await self._session.scalars(
            select(OutboxORM)
            .where(OutboxORM.published_at.is_(None))
            .order_by(OutboxORM.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        return [outbox_to_message(row) for row in rows]

    async def mark_published(self, ids: Sequence[UUID]) -> None:
        if not ids:
            return
        await self._session.execute(
            update(OutboxORM)
            .where(OutboxORM.id.in_(ids))
            .values(published_at=func.now())
        )

    async def mark_failed(self, message_id: UUID, error: str) -> None:
        await self._session.execute(
            update(OutboxORM)
            .where(OutboxORM.id == message_id)
            .values(attempts=OutboxORM.attempts + 1, last_error=error[:1000])
        )
