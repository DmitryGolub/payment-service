from dataclasses import dataclass
from typing import Any

from faststream.rabbit import RabbitBroker, RabbitMessage

from app.infrastructure.broker.topology import (
    DLQ_ROUTING_KEY,
    MAX_RETRIES,
    payments_exchange,
    retry_routing_key,
)

RETRY_COUNT_HEADER = "x-retry-count"
LAST_ERROR_HEADER = "x-last-error"
MAX_ERROR_LENGTH = 500


@dataclass(frozen=True, slots=True)
class Route:
    routing_key: str
    retry_count: int


def next_route(retry_count: int, *, retryable: bool) -> Route:
    if retryable and retry_count < MAX_RETRIES:
        attempt = retry_count + 1
        return Route(retry_routing_key(attempt), attempt)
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
        retry_count = int(msg.headers.get(RETRY_COUNT_HEADER, 0))
        route = next_route(retry_count, retryable=retryable)

        await self._broker.publish(
            body,
            exchange=payments_exchange,
            routing_key=route.routing_key,
            message_id=msg.message_id,
            headers={
                RETRY_COUNT_HEADER: route.retry_count,
                LAST_ERROR_HEADER: error[:MAX_ERROR_LENGTH],
            },
            persist=True,
        )
