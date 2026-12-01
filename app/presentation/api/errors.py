import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.domain.payments.exceptions import PaymentError, PaymentNotFoundError

logger = logging.getLogger(__name__)

_STATUS_BY_ERROR: dict[type[PaymentError], int] = {
    PaymentNotFoundError: status.HTTP_404_NOT_FOUND,
}


async def payment_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, PaymentError)

    for error_type, code in _STATUS_BY_ERROR.items():
        if isinstance(exc, error_type):
            return JSONResponse(status_code=code, content={"detail": str(exc)})

    logger.warning("Unmapped domain error: %r", exc)

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(PaymentError, payment_error_handler)
