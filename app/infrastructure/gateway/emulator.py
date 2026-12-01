import asyncio
import random

from app.domain.payments.entity import Payment
from app.domain.payments.values import Status


class PaymentGatewayEmulator:

    @staticmethod
    async def charge(payment: Payment) -> Status:
        await asyncio.sleep(random.uniform(2, 5))
        return Status.succeeded if random.random() < 0.9 else Status.failed
