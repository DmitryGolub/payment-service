from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.presentation.api.errors import register_exception_handlers
from app.presentation.api.routers.payments import router as payments_router
from app.infrastructure.db.session import engine
from app.infrastructure.logs import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    setup_logging()

    app = FastAPI(title="Payment service", version="1.0.0", lifespan=lifespan)

    app.include_router(payments_router)

    register_exception_handlers(app)

    return app


app = create_app()
