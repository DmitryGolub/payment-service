# Payment service

## Запуск

```bash
cp .env.example .env
docker compose up --build
```

- Swagger: http://localhost:8000/docs
- RabbitMQ UI: http://localhost:15672 (guest / guest)

## Проверка

Webhook-адрес удобно взять на https://webhook.site.

Создать платёж:

```bash
curl -X POST localhost:8000/api/v1/payments \
  -H "X-API-Key: change-me" \
  -H "Idempotency-Key: order-1" \
  -H "Content-Type: application/json" \
  -d '{"amount": "100.50", "currency": "RUB", "description": "Заказ 1", "metadata": {"order_id": 1}, "webhook_url": "https://webhook.site/<id>"}'
```

Повторный запрос с тем же `Idempotency-Key` вернёт тот же `payment_id`.

Получить платёж (через 2–5 с статус станет `succeeded` или `failed`, на webhook придёт уведомление):

```bash
curl -H "X-API-Key: change-me" localhost:8000/api/v1/payments/<payment_id>
```

Без ключа — 401:

```bash
curl -i localhost:8000/api/v1/payments/<payment_id>
```

Retry и DLQ — webhook, который не отвечает:

```bash
curl -X POST localhost:8000/api/v1/payments \
  -H "X-API-Key: change-me" \
  -H "Idempotency-Key: order-2" \
  -H "Content-Type: application/json" \
  -d '{"amount": "10", "currency": "USD", "description": "Заказ 2", "webhook_url": "http://localhost:1/hook"}'
```

После 3 попыток (сразу, через 1 с, через 2 с) сообщение окажется в очереди `payments.dlq`: RabbitMQ UI → Queues → `payments.dlq` → Get messages.
