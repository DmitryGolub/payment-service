from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.domain.payments.entity import Payment
from app.domain.ports.uow import UnitOfWork
from app.domain.payments.exceptions import PaymentNotFoundError


@dataclass(frozen=True)
class GetPaymentCommand:
    payment_id: uuid.UUID


@dataclass(frozen=True)
class GetPaymentResult:
    payment: Payment


class GetPaymentUseCase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, cmd: GetPaymentCommand) -> GetPaymentResult:
        async with self._uow:
            payment = await self._uow.payments.get(cmd.payment_id)

            if payment is None:
                raise PaymentNotFoundError(payment_id=cmd.payment_id)

        return GetPaymentResult(payment=payment)
