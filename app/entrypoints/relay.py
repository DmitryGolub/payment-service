import asyncio
import logging
import signal

from app.infrastructure.broker.topology import broker, declare_topology
from app.infrastructure.db.session import engine, session_factory
from app.infrastructure.outbox.relay import OutboxRelay


async def main() -> None:
    logging.basicConfig(level=logging.INFO)

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    await broker.connect()
    try:
        await declare_topology(broker)
        relay = OutboxRelay(session_factory=session_factory, broker=broker)
        await relay.run(stop)
    finally:
        await broker.close()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
