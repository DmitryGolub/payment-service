from app.domain.payments.entity import Payment
from app.infrastructure.db.models.payment import PaymentORM


def payment_to_entity(row: PaymentORM) -> Payment:
    return Payment(
        id=row.id,
        amount=row.amount,
        currency=row.currency,
        description=row.description,
        meta=row.meta,
        status=row.status,
        idempotency_key=row.idempotency_key,
        webhook_url=row.webhook_url,
        created_at=row.created_at,
        processed_at=row.processed_at,
    )


def payment_to_orm(payment: Payment) -> PaymentORM:
    return PaymentORM(
        id=payment.id,
        amount=payment.amount,
        currency=payment.currency,
        description=payment.description,
        meta=payment.meta,
        status=payment.status,
        idempotency_key=payment.idempotency_key,
        webhook_url=payment.webhook_url,
    )
