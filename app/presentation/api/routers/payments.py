from fastapi import APIRouter, Depends, status, Header
from typing import Annotated

from app.presentation.api.deps.auth import verify_api_key
from app.presentation.api.deps.payments import (
    get_get_payment_use_case,
    get_create_payment_use_case,
)
from app.presentation.api.presenters.payments import (
    payment_to_response,
    create_result_to_response,
)

from app.application.get_payment import GetPaymentCommand, GetPaymentUseCase
from app.application.create_payment import CreatePaymentCommand, CreatePaymentUseCase

from app.presentation.api.schemas.get_payment import GetPaymentResponse
from app.presentation.api.schemas.create_payment import (
    CreatePaymentRequest,
    CreatePaymentResponse,
)

from uuid import UUID


router = APIRouter(
    prefix="/api/v1/payments", tags=["payments"], dependencies=[Depends(verify_api_key)]
)


@router.get("/{payment_id}", response_model=GetPaymentResponse)
async def get_payment(
    payment_id: UUID, use_case: GetPaymentUseCase = Depends(get_get_payment_use_case)
) -> GetPaymentResponse:
    command = GetPaymentCommand(payment_id=payment_id)

    result = await use_case.execute(command)

    return payment_to_response(result.payment)


@router.post(
    "", status_code=status.HTTP_202_ACCEPTED, response_model=CreatePaymentResponse
)
async def create_payment(
    body: CreatePaymentRequest,
    idempotency_key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=1, max_length=255)
    ],
    use_case: CreatePaymentUseCase = Depends(get_create_payment_use_case),
) -> CreatePaymentResponse:
    command = CreatePaymentCommand(
        amount=body.amount,
        currency=body.currency,
        description=body.description,
        metadata=body.metadata,
        webhook_url=str(body.webhook_url),
        idempotency_key=idempotency_key,
    )

    result = await use_case.execute(command)

    return create_result_to_response(result)
