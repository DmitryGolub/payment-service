from faststream.rabbit import ExchangeType, RabbitBroker, RabbitExchange, RabbitQueue

from app.config import settings


EXCHANGE_NAME = "payments"
NEW_ROUTING_KEY = "payments.new"
DLQ_ROUTING_KEY = "payments.dlq"
RETRY_DELAYS_MS = [1000, 2000]
MAX_RETRIES = len(RETRY_DELAYS_MS)


broker = RabbitBroker(settings.rabbitmq_url)
payments_exchange = RabbitExchange(
    EXCHANGE_NAME, type=ExchangeType.DIRECT, durable=True
)
new_queue = RabbitQueue("payments.new", durable=True, routing_key=NEW_ROUTING_KEY)
dlq_queue = RabbitQueue("payments.dlq", durable=True, routing_key=DLQ_ROUTING_KEY)


def retry_routing_key(attempt: int) -> str:
    return f"payments.retry.{attempt}"


retry_queues = [
    RabbitQueue(
        retry_routing_key(attempt),
        durable=True,
        routing_key=retry_routing_key(attempt),
        arguments={
            "x-message-ttl": delay_ms,
            "x-dead-letter-exchange": EXCHANGE_NAME,
            "x-dead-letter-routing-key": NEW_ROUTING_KEY,
        },
    )
    for attempt, delay_ms in enumerate(RETRY_DELAYS_MS, start=1)
]


async def declare_topology(broker: RabbitBroker) -> None:
    exchange = await broker.declare_exchange(payments_exchange)

    for queue in [new_queue, dlq_queue, *retry_queues]:
        declared = await broker.declare_queue(queue)
        await declared.bind(exchange, routing_key=queue.routing_key)
