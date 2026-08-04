# Redis (Layer 4/5 hot aggregation – minimal)

## Local

- Host: `localhost:16379` (mapped from container `6379`)
- No password (demo only)

## Key contract (Layer 4)

```text
page:{page_type}:active_users = <approx distinct session count>
```

TTL demo: ~120 seconds (refined in Layer 5).
