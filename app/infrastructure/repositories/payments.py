from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.payments.entity import Payment
from app.domain.payments.exceptions import DuplicateIdempotencyKeyError
from app.domain.payments.values import Status
from app.infrastructure.mappers.payment import payment_to_entity, payment_to_orm
from app.infrastructure.db.models.payment import PaymentORM


class SqlAlchemyPaymentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.seen: list[Payment] = []

    async def add(self, payment: Payment) -> None:
        row = payment_to_orm(payment)
        self._session.add(row)
        try:
            await self._session.flush()
        except IntegrityError as e:
            if "uq_payments_idempotency_key" in str(e.orig):
                raise DuplicateIdempotencyKeyError(payment.idempotency_key) from e
            raise
        await self._session.refresh(row)
        payment.created_at = row.created_at
        self.seen.append(payment)

    async def get(self, payment_id: UUID) -> Payment | None:
        row = await self._session.get(PaymentORM, payment_id)
        return self._track(row)

    async def get_by_idempotency_key(self, key: str) -> Payment | None:
        row = await self._session.scalar(
            select(PaymentORM).where(PaymentORM.idempotency_key == key)
        )
        return self._track(row)

    async def mark_processed(self, payment_id: UUID, status: Status) -> bool:
        result = await self._session.execute(
            update(PaymentORM)
            .where(PaymentORM.id == payment_id, PaymentORM.status == Status.pending)
            .values(status=status, processed_at=func.now())
        )
        return result.rowcount == 1

    def _track(self, row: PaymentORM | None) -> Payment | None:
        if row is None:
            return None
        payment = payment_to_entity(row)
        self.seen.append(payment)
        return payment
