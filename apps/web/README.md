# Web (Layer 1 – Data Collection)

E-commerce demo + DataLayer + Tracking SDK (batch via `fetch` / `sendBeacon`).

## Setup

```bash
npm ci
cp .env.example .env
```

## Scripts

```bash
npm run dev
npm run typecheck
npm run lint
npm test
npm run build
```

## Architecture notes

Chi tiết các module quan trọng trong `src/`: [agent-documents/apps-web-src.md](../../agent-documents/apps-web-src.md).

## Notes

- `VITE_INGESTION_URL` defaults to `http://localhost:8000`.
- Batch posts are fail-soft until Layer 2 Ingestion is ready.
