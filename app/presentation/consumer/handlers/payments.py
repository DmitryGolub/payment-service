import logging
from typing import Any

from faststream import AckPolicy, Depends
from faststream.rabbit import RabbitMessage, RabbitRouter
from pydantic import ValidationError

from app.application.process_payment import ProcessPaymentUseCase
from app.domain.payments.exceptions import PaymentNotFoundError
from app.infrastructure.broker.retry import RetryPublisher
from app.infrastructure.broker.topology import new_queue, payments_exchange
from app.presentation.consumer.deps import (
    get_process_payment_use_case,
    get_retry_publisher,
)
from app.presentation.consumer.schemas import PaymentCreatedEvent

logger = logging.getLogger(__name__)

router = RabbitRouter()


@router.subscriber(new_queue, payments_exchange, ack_policy=AckPolicy.NACK_ON_ERROR)
async def handle_payment_created(
    body: dict[str, Any],
    msg: RabbitMessage,
    use_case: ProcessPaymentUseCase = Depends(get_process_payment_use_case),
    retry: RetryPublisher = Depends(get_retry_publisher),
) -> None:
    try:
        event = PaymentCreatedEvent.model_validate(body)
        await use_case.execute(event.payment_id)
    except (ValidationError, PaymentNotFoundError) as e:
        await retry.reroute(body, msg, retryable=False, error=repr(e))
    except Exception as e:
        logger.exception("Failed to process message %s", msg.message_id)
        await retry.reroute(body, msg, retryable=True, error=repr(e))
