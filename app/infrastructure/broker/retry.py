import logging
from dataclasses import dataclass
from typing import Any

from faststream.rabbit import RabbitBroker, RabbitMessage

from app.infrastructure.broker.topology import (
    DLQ_ROUTING_KEY,
    MAX_RETRIES,
    payments_exchange,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Route:
    routing_key: str
    retry_count: int


def next_route(retry_count: int, retryable: bool) -> Route:

    if retryable and retry_count < MAX_RETRIES:
        attempt = retry_count + 1
        return Route(f"payments.retry.{attempt}", attempt)

    return Route(DLQ_ROUTING_KEY, retry_count)


class RetryPublisher:
    def __init__(self, broker: RabbitBroker) -> None:
        self._broker = broker

    async def reroute(
        self,
        body: dict[str, Any],
        msg: RabbitMessage,
        *,
        retryable: bool,
        error: str,
    ) -> None:
        retry_count = int(msg.headers.get("x-retry-count", 0))
        route = next_route(retry_count, retryable=retryable)

        await self._broker.publish(
            body,
            exchange=payments_exchange,
            routing_key=route.routing_key,
            message_id=msg.message_id,
            headers={
                "x-retry-count": route.retry_count,
                "x-last-error": error[:500],
            },
            persist=True,
        )

        if route.routing_key == DLQ_ROUTING_KEY:
            logger.error("Message %s moved to DLQ: %s", msg.message_id, error)
        else:
            logger.warning(
                "Message %s scheduled for retry %d: %s",
                msg.message_id,
                route.retry_count,
                error,
            )
