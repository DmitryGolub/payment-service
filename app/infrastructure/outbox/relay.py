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

    async def run(self, stop: asyncio.Event) -> None:
        logger.info("Outbox relay started")
        while not stop.is_set():
            try:
                processed = await self.process_batch()
            except Exception:
                logger.exception("Outbox relay iteration failed")
                processed = 0
            if processed == 0:
                try:
                    await asyncio.wait_for(stop.wait(), timeout=self._poll_interval)
                except TimeoutError:
                    pass
        logger.info("Outbox relay stopped")

    async def process_batch(self) -> int:
        async with self._session_factory() as session:
            outbox = SqlAlchemyOutboxRepository(session)
            messages = await outbox.fetch_unpublished(limit=self._batch_size)
            if not messages:
                return 0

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
            logger.info(
                "Published %d/%d outbox messages", len(published_ids), len(messages)
            )
            return len(messages)
