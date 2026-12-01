from fastapi.params import Depends

from app.presentation.api.deps.core import get_uow
from app.application.create_payment import CreatePaymentUseCase
from app.domain.ports.uow import UnitOfWork
from app.application.get_payment import GetPaymentUseCase


def get_get_payment_use_case(uow: UnitOfWork = Depends(get_uow)) -> GetPaymentUseCase:
    return GetPaymentUseCase(uow)


def get_create_payment_use_case(
    uow: UnitOfWork = Depends(get_uow),
) -> CreatePaymentUseCase:
    return CreatePaymentUseCase(uow)
