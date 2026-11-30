from fastapi import APIRouter, Depends

from app.api.deps.auth import verify_api_key
from app.api.deps.payments import get_get_payment_use_case
from app.api.presenters.payments import payment_to_response

from app.application.get_payment import GetPaymentCommand, GetPaymentUseCase

from app.api.schemas.get_payment import GetPaymentResponse

from uuid import UUID


router = APIRouter(
    prefix="/api/v1/payments", tags=["payments"], dependencies=[Depends(verify_api_key)]
)

@router.get("/{payment_id}", response_model=GetPaymentResponse)
async def get_payment(
    payment_id: UUID,
    use_case: GetPaymentUseCase = Depends(get_get_payment_use_case)
) -> GetPaymentResponse:
    command = GetPaymentCommand(payment_id=payment_id)

    result = await use_case.execute(command)

    return payment_to_response(result.payment)
