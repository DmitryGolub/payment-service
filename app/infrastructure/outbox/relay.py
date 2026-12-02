import asyncio
import logging

from faststream.rabbit import RabbitBroker
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.payments.events import PaymentCreated
from app.infrastructure.broker.topology import NEW_ROUTING_KEY, payments_exchange
from app.infrastructure.outbox.serializer import EVENT_TYPES
from app.infrastructure.repositories.outbox import SqlAlchemyOutboxRepository

logger = logging.getLogger(__name__)

ROUTING_BY_EVENT: dict[str, str] = {
    EVENT_TYPES[PaymentCreated]: NEW_ROUTING_KEY,
}


class OutboxRelay:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        broker: RabbitBroker,
        batch_size: int = 100,
        poll_interval: float = 1.0,
    ) -> None:
        self._session_factory = session_factory
        self._broker = broker
        self._batch_size = batch_size
        self._poll_interval = poll_interval
        self._running = False
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        self._running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            await self._task
            self._task = None

    async def _run(self) -> None:
        while self._running:
            try:
                await self._process_batch()
            except Exception:
                logger.exception("Outbox relay iteration failed")
            await asyncio.sleep(self._poll_interval)

    async def _process_batch(self) -> None:
        async with self._session_factory() as session:
            outbox = SqlAlchemyOutboxRepository(session)
            messages = await outbox.fetch_unpublished(limit=self._batch_size)

            published_ids = []
            for message in messages:
                try:
                    await self._broker.publish(
                        message.payload,
                        exchange=payments_exchange,
                        routing_key=ROUTING_BY_EVENT[message.event_type],
                        message_id=str(message.id),
                        persist=True,
                    )
                    published_ids.append(message.id)
                except Exception as e:
                    logger.exception("Failed to publish outbox message %s", message.id)
                    await outbox.mark_failed(message.id, repr(e))

            await outbox.mark_published(published_ids)
            await session.commit()
