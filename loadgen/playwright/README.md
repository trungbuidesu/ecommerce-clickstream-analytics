# Playwright loadgen (Layer 1)

Simulates a browser shopping session against `apps/web`.

## Setup

```bash
npm ci
npx playwright install chromium
```

Nếu lỗi thiếu `chrome.exe` / `Executable doesn't exist`, chạy lại `npx playwright install chromium` (hoặc `npx playwright install`).

## Run

Start nothing manually if using config `webServer`, or run web separately:

```bash
npm test
```

Headed (xem cửa sổ Chromium) + chậm action:

```powershell
$env:PW_SLOW_MO='1000'
npx playwright test --headed --workers=1
```

Runbook đầy đủ (stack + verify): [docs/GETTING_STARTED.md](../../docs/GETTING_STARTED.md).
