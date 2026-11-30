from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.domain.payments.values import Currency, Status


@dataclass(slots=True, kw_only=True)
class Payment:
    id: uuid.UUID
    amount: Decimal
    currency: Currency
    description: str
    idempotency_key: str
    webhook_url: str
    meta: dict[str, Any] = field(default_factory=dict)
    status: Status = Status.pending
    created_at: datetime | None = None
    processed_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.amount <= 0:
            raise ValueError("amount must be positive")

    @classmethod
    def create(
        cls,
        *,
        amount: Decimal,
        currency: Currency,
        description: str,
        idempotency_key: str,
        webhook_url: str,
        meta: dict[str, Any] | None = None,
    ) -> Payment:
        return cls(
            id=uuid.uuid4(),
            amount=amount,
            currency=currency,
            description=description,
            idempotency_key=idempotency_key,
            webhook_url=webhook_url,
            meta=meta or {},
        )
