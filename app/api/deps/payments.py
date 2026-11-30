from fastapi.params import Depends

from app.api.deps.core import get_uow
from app.domain.ports.uow import UnitOfWork
from app.application.get_payment import GetPaymentUseCase


def get_get_payment_use_case(uow: UnitOfWork = Depends(get_uow)) -> GetPaymentUseCase:
    return GetPaymentUseCase(uow)
