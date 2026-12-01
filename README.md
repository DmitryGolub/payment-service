# Payment service

Асинхронный сервис обработки платежей. Принимает платёж, обрабатывает его через эмулятор платёжного шлюза и сообщает результат на webhook клиента.

Стек: FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), PostgreSQL, RabbitMQ (FastStream), Alembic, Docker.

## Запуск

```bash
cp env.example .env
docker compose up --build
```

Поднимутся:

- `postgres`, `rabbitmq`
- `migrate` — применяет миграции и завершается
- `api` — http://localhost:8000, Swagger на `/docs`
- `relay` — публикует события из outbox в RabbitMQ
- `consumer` — обрабатывает платежи и шлёт webhook

UI RabbitMQ: http://localhost:15672 (guest / guest).

API-ключ задаётся в `.env` (`API_KEY`), по умолчанию `change-me`.

## API

Все запросы требуют заголовок `X-API-Key`.

### Создать платёж

```bash
curl -i -X POST localhost:8000/api/v1/payments \
  -H "X-API-Key: change-me" \
  -H "Idempotency-Key: order-42" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": "100.50",
    "currency": "RUB",
    "description": "Оплата заказа 42",
    "metadata": {"order_id": 42},
    "webhook_url": "https://webhook.site/<your-id>"
  }'
```

Ответ `202 Accepted`:

```json
{"payment_id": "169910b1-...", "status": "pending", "created_at": "2026-10-06T14:45:44Z"}
```

Повторный запрос с тем же `Idempotency-Key` вернёт тот же платёж, новый не создаётся.

### Получить платёж

```bash
curl -H "X-API-Key: change-me" localhost:8000/api/v1/payments/<payment_id>
```

### Ошибки

| Код | Когда |
|-----|-------|
| 401 | нет или неверный `X-API-Key` |
| 404 | платёж не найден |
| 422 | невалидное тело, нет `Idempotency-Key`, неизвестная валюта, сумма ≤ 0 |

### Webhook

После обработки на `webhook_url` уходит POST:

```json
{
  "payment_id": "169910b1-...",
  "status": "succeeded",
  "amount": "100.50",
  "currency": "RUB",
  "processed_at": "2026-10-06T14:45:49Z"
}
```

Доставка at-least-once: в редких случаях webhook может прийти повторно, получатель должен это учитывать.

## Как это работает

```
POST /payments ──► [одна транзакция: payment + outbox] ──► 202
relay ──► читает outbox ──► exchange "payments" ──► очередь payments.new
consumer ──► эмуляция (2–5 с, 90% успех) ──► статус в БД ──► webhook
    ошибка ──► payments.retry.1 (1 с) / payments.retry.2 (2 с) ──► обратно в payments.new
    3-я ошибка ──► payments.dlq
```

### Outbox

API не публикует в RabbitMQ напрямую. Платёж и событие пишутся в одной транзакции, а relay отдельно забирает события из таблицы `outbox` и публикует их. Так событие не теряется, если брокер недоступен или процесс упал между записью в БД и публикацией.

Relay берёт события через `SELECT ... FOR UPDATE SKIP LOCKED`, поэтому можно запустить несколько экземпляров. Сообщения публикуются persistent, с подтверждением от брокера.

### Идемпотентность

- **API:** unique constraint на `idempotency_key` в БД. Проверка через SELECT перед INSERT не защищает от параллельных запросов, constraint защищает.
- **Consumer:** статус меняется условным `UPDATE ... WHERE status = 'pending'`. При повторной доставке сообщения эмуляция не запускается заново, повторяется только отправка webhook.

### Retry и DLQ

- 3 попытки с учётом исходной: сразу, через 1 с, через 2 с. Потом сообщение уходит в `payments.dlq`.
- Задержка реализована очередями с TTL и dead letter exchange: сообщение лежит в `payments.retry.N`, а после истечения TTL RabbitMQ сам возвращает его в `payments.new`. Номер попытки передаётся в заголовке `x-retry-count`.
- Невалидный payload и несуществующий платёж уходят в DLQ сразу, без ретраев: повтор не поможет.
- Отказ шлюза (10%) — это не ошибка, а результат: платёж получает `failed`, клиенту уходит обычный webhook.

Посмотреть DLQ: UI RabbitMQ → Queues → `payments.dlq` → Get messages. В заголовке `x-last-error` лежит причина.

## Структура

```
app/
  presentation/
    api/           роуты, схемы, авторизация, маппинг ошибок
    consumer/      FastStream-обработчики, схемы событий, зависимости
  application/     use cases: create, get, process payment
  domain/          сущности, value objects, исключения, порты (интерфейсы)
  infrastructure/
    db/            ORM-модели, репозитории, UoW, мапперы
    broker/        топология RabbitMQ, политика ретраев
    outbox/        сообщения outbox, сериализация доменных событий, relay
    gateway/       эмулятор платёжного шлюза
    webhooks/      HTTP-клиент для webhook
  entrypoints/     точки входа процессов: api, relay, consumer
migrations/        Alembic
```

## Что можно улучшить

- Не ретраить 4xx от webhook (кроме 408/429): сейчас ретраится любая ошибка.
- Хранить хэш тела запроса и отвечать 409, если тот же `Idempotency-Key` пришёл с другим телом.
- Отдельно хранить статус доставки webhook (`webhook_sent_at`), чтобы не слать его повторно.
- Тесты на идемпотентность и outbox.
- Чистка старых записей outbox.