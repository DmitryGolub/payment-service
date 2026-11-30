from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4
from decimal import Decimal

from app.domain.outbox.entity import OutboxMessage
from app.domain.payments.values import Currency, Status
from app.domain.ports.uow import UnitOfWork
from app.domain.payments.entity import Payment
from app.domain.payments.exceptions import DuplicateIdempotencyKeyError


@dataclass(frozen=True)
class CreatePaymentCommand:
    amount: Decimal
    currency: Currency
    description: str
    metadata: dict[str, Any]
    webhook_url: str

    idempotency_key: str


@dataclass(frozen=True)
class CreatePaymentResult:
    payment_id: UUID
    status: Status
    created_at: datetime | None


class CreatePaymentUseCase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, cmd: CreatePaymentCommand) -> CreatePaymentResult:
        try:
            async with self._uow:
                payment = Payment.create(
                    amount=cmd.amount,
                    currency=cmd.currency,
                    description=cmd.description,
                    meta=cmd.metadata,
                    webhook_url=cmd.webhook_url,
                    idempotency_key=cmd.idempotency_key,
                )

                await self._uow.payments.add(payment=payment)

                outbox_message = OutboxMessage(
                    id=uuid4(),
                    aggregate_id=payment.id,
                    event_type="payment.created",
                    payload={"payment_id": str(payment.id)},
                )

                await self._uow.outbox.add(outbox_message)

                await self._uow.commit()

            return CreatePaymentResult(
                payment_id=payment.id,
                status=payment.status,
                created_at=payment.created_at,
            )

        except DuplicateIdempotencyKeyError:
            async with self._uow:
                exist_payment = await self._uow.payments.get_by_idempotency_key(key=cmd.idempotency_key)

                if exist_payment is None:
                    raise RuntimeError(
                        f"Idempotency conflict for key {cmd.idempotency_key!r}, but payment not found"
                    )

                return CreatePaymentResult(
                    payment_id=exist_payment.id,
                    status=exist_payment.status,
                    created_at=exist_payment.created_at,
                )



