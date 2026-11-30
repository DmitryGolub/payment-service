from datetime import datetime
from typing import Any
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl
from decimal import Decimal

from app.domain.payments.values import Currency, Status


class CreatePaymentRequest(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    currency: Currency
    description: str = Field(max_length=256)
    metadata: dict[str, Any] = Field(default_factory=dict)
    webhook_url: HttpUrl


class CreatePaymentResponse(BaseModel):
    payment_id: UUID
    status: Status
    created_at: datetime
