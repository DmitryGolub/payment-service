import asyncio
import random

from app.domain.payments.entity import Payment
from app.domain.payments.values import Status


class PaymentGatewayEmulator:
    def __init__(
        self, success_rate: float = 0.9, min_delay: float = 2.0, max_delay: float = 5.0
    ) -> None:
        self._success_rate = success_rate
        self._min_delay = min_delay
        self._max_delay = max_delay

    async def charge(self, payment: Payment) -> Status:
        await asyncio.sleep(random.uniform(self._min_delay, self._max_delay))
        return (
            Status.succeeded if random.random() < self._success_rate else Status.failed
        )
