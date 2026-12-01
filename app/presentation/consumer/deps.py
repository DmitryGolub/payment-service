import httpx
from faststream import Context
from faststream.rabbit import RabbitBroker

from app.application.process_payment import ProcessPaymentUseCase
from app.infrastructure.broker.retry import RetryPublisher
from app.infrastructure.db.session import session_factory
from app.infrastructure.gateway.emulator import PaymentGatewayEmulator
from app.infrastructure.uow import SqlAlchemyUnitOfWork
from app.infrastructure.webhooks.client import WebhookClient


def get_process_payment_use_case(
    http_client: httpx.AsyncClient = Context("http_client"),
) -> ProcessPaymentUseCase:
    return ProcessPaymentUseCase(
        uow=SqlAlchemyUnitOfWork(session_factory),
        gateway=PaymentGatewayEmulator(),
        notifier=WebhookClient(http_client),
    )


def get_retry_publisher(broker: RabbitBroker = Context("broker")) -> RetryPublisher:
    return RetryPublisher(broker)
