from datetime import datetime

from typing import Any

from uuid import UUID

from dataclasses import dataclass


@dataclass(slots=True)
class OutboxMessage:
    id: UUID
    aggregate_id: UUID
    event_type: str
    payload: dict[str, Any]
    created_at: datetime | None = None
