from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.outbox import OutboxORM
from app.domain.outbox.entity import OutboxMessage


class SqlAlchemyOutboxRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, message: OutboxMessage) -> None:
        self._session.add(
            OutboxORM(
                id=message.id,
                aggregate_id=message.aggregate_id,
                event_type=message.event_type,
                payload=message.payload,
            )
        )

    async def fetch_unpublished(self, limit: int) -> list[OutboxMessage]:
        rows = await self._session.scalars(
            select(OutboxORM)
            .where(OutboxORM.published_at.is_(None))
            .order_by(OutboxORM.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        return [
            OutboxMessage(
                id=r.id,
                aggregate_id=r.aggregate_id,
                event_type=r.event_type,
                payload=r.payload,
                created_at=r.created_at,
            )
            for r in rows
        ]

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
