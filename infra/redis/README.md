# Redis (Layer 5 – Hot Path)

## Local

| | |
|---|---|
| Host | `localhost:16379` → container `6379` |
| Auth | none (demo only) |
| TTL | **120 seconds** (`REDIS_TTL_SEC`) — chốt Layer 5 |

## Key contract (chốt)

```text
page:{page_type}:active_users = <approx distinct session count in recent window>
```

Example: `page:product_list:active_users` → `1`

Writer: Spark Layer 4 (`foreachBatch`).  
Reader (Layer 6): FOMO badge / `fomo-api` — `GET` by key, target latency &lt; 10ms.
