from app.api.schemas.get_payment import GetPaymentResponse
from app.domain.payments.entity import Payment


def payment_to_response(
    payment: Payment
) -> GetPaymentResponse:
    return GetPaymentResponse(
        id=payment.id,
        amount=payment.amount,
        currency=payment.currency,
        description=payment.description,
        idempotency_key=payment.idempotency_key,
        webhook_url=payment.webhook_url,
        meta=payment.meta,
        status=payment.status,
        created_at=payment.created_at,
        processed_at=payment.processed_at
    )
