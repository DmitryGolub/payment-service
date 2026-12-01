from uuid import UUID
from dataclasses import field
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from app.domain.payments.values import Currency, Status


class GetPaymentResponse(BaseModel):
    id: UUID
    amount: float
    currency: Currency
    description: str
    idempotency_key: str
    webhook_url: str
    meta: dict[str, Any] = Field(default_factory=dict)
    status: Status
    created_at: datetime
    processed_at: datetime | None = None
