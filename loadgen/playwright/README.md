# Playwright loadgen (Layer 1)

Simulates browser shopping sessions against `apps/web`.

Protocol thực nghiệm: [docs/EXPERIMENT_DESIGN.md](../../docs/EXPERIMENT_DESIGN.md).

## Setup

```bash
npm ci
npx playwright install chromium
```

Nếu lỗi thiếu `chrome.exe` / `Executable doesn't exist`, chạy lại `npx playwright install chromium` (hoặc `npx playwright install`).

## Run (single / headed)

Start nothing manually if using config `webServer`, or run web separately:

```bash
npm test
```

Headed + chậm action:

```powershell
$env:PW_SLOW_MO='1000'
npx playwright test --headed --workers=1
```

## Load matrix (intensity)

| npm script | Workers | `repeat-each` | Map intensity |
|---|---|---|---|
| `npm run test:load:light` | 1 | 3 | light |
| `npm run test:load:medium` | 3 | 5 | medium |
| `npm run test:load:heavy` | 5 | 8 | heavy |

Chạy **một** intensity tại một thời điểm. Stack (Compose + ingestion + Spark) phải up theo [GETTING_STARTED](../../docs/GETTING_STARTED.md).

Sau run: thu thập metrics với [../eval/README.md](../eval/README.md).

Runbook: [docs/GETTING_STARTED.md](../../docs/GETTING_STARTED.md).
