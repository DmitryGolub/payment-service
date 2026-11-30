from app.infrastructure.db.models.outbox import OutboxORM
from app.domain.ports.repositories.outbox import OutboxMessage


def outbox_to_message(row: OutboxORM) -> OutboxMessage:
    return OutboxMessage(
        id=row.id,
        aggregate_id=row.aggregate_id,
        event_type=row.event_type,
        payload=row.payload,
        created_at=row.created_at,
    )


def outbox_to_orm(message: OutboxMessage) -> OutboxORM:
    return OutboxORM(
        id=message.id,
        aggregate_id=message.aggregate_id,
        event_type=message.event_type,
        payload=message.payload,
    )
