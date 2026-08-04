# Local Redpanda (Layer 3 – Message Broker)

## Ports

| Service | Host | Ghi chú |
|---|---|---|
| Kafka API | `localhost:19092` | Tránh clash Kafka khác trên `9092` |
| Redpanda Console | http://localhost:28080 | UI xem topic / message |
| Schema Registry | `localhost:28081` | Có trong image; L3 không dùng |
| Pandaproxy | `localhost:28082` | Có trong image; L3 không dùng |

## Topics (demo policy)

| Topic | Partitions | RF | Retention |
|---|---|---|---|
| `clickstream.raw-events` | 6 | 1 | 48h (`retention.ms=172800000`) |
| `clickstream.invalid-events` | 6 | 1 | 48h |

**Partition key (producer L2):** `session_id` — giữ thứ tự event trong session.

Bootstrap topics: service `redpanda-init` chạy [`create-topics.sh`](./create-topics.sh) (idempotent).

> Không thể giảm số partition. Nếu cần reset: `docker compose down -v` rồi `up` lại.

## Start

Từ root repo:

```bash
docker compose up -d
docker compose run --rm redpanda-init
```

Ingestion API env: `REDPANDA_BOOTSTRAP_SERVERS=localhost:19092` (xem `apps/ingestion-api/.env.example`).

## Smoke consume (logging bắt buộc)

Tái dùng deps `apps/ingestion-api` (`aiokafka` + `structlog`). Log JSON: topic, partition, offset, `session_id` (key), `event_type` — **không** dump payload đầy đủ.

```bash
cd apps/ingestion-api
uv run python ../../infra/redpanda/smoke_consume.py --max-messages 5 --timeout-sec 20
```

Hoặc consume CLI:

```bash
docker compose exec redpanda rpk topic consume clickstream.raw-events --brokers redpanda:9092 -n 1
```

## Layer sau

Layer 4 (Spark) sẽ consume cùng contract; broker chỉ buffer & fan-out.
