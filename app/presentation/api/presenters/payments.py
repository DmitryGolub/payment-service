from app.presentation.api.schemas.get_payment import GetPaymentResponse
from app.presentation.api.schemas.create_payment import CreatePaymentResponse
from app.application.create_payment import CreatePaymentResult
from app.domain.payments.entity import Payment


def payment_to_response(payment: Payment) -> GetPaymentResponse:
    return GetPaymentResponse(
        id=payment.id,
        amount=payment.amount,
        currency=payment.currency,
        description=payment.description,
        idempotency_key=payment.idempotency_key,
        webhook_url=payment.webhook_url,
        metadata=payment.meta,
        status=payment.status,
        created_at=payment.created_at,
        processed_at=payment.processed_at,
    )


def create_result_to_response(result: CreatePaymentResult) -> CreatePaymentResponse:
    return CreatePaymentResponse(
        payment_id=result.payment_id,
        status=result.status,
        created_at=result.created_at,
    )
