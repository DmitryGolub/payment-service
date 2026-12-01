import httpx

from app.domain.payments.entity import Payment


class WebhookClient:
    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def notify(self, payment: Payment) -> None:
        payload = {
            "payment_id": str(payment.id),
            "status": payment.status.value,
            "amount": str(payment.amount),
            "currency": payment.currency.value,
            "processed_at": payment.processed_at.isoformat()
            if payment.processed_at
            else None,
        }
        response = await self._http.post(payment.webhook_url, json=payload)
        response.raise_for_status()
