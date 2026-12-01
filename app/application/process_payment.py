from uuid import UUID

from app.domain.payments.entity import Payment
from app.domain.payments.exceptions import PaymentNotFoundError
from app.domain.ports.gateway import PaymentGateway
from app.domain.ports.notifier import PaymentNotifier
from app.domain.ports.uow import UnitOfWork


class ProcessPaymentUseCase:
    def __init__(
        self, uow: UnitOfWork, gateway: PaymentGateway, notifier: PaymentNotifier
    ) -> None:
        self._uow = uow
        self._gateway = gateway
        self._notifier = notifier

    async def execute(self, payment_id: UUID) -> None:
        payment = await self._load(payment_id)

        if not payment.is_final:
            status = await self._gateway.charge(payment)
            async with self._uow:
                await self._uow.payments.mark_processed(payment.id, status)
                await self._uow.commit()
            payment = await self._load(payment_id)

        await self._notifier.notify(payment)

    async def _load(self, payment_id: UUID) -> Payment:
        async with self._uow:
            payment = await self._uow.payments.get(payment_id)
        if payment is None:
            raise PaymentNotFoundError(payment_id)
        return payment
