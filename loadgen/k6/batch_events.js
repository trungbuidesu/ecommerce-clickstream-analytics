/**
 * k6 loadgen: POST /v1/events/batch against Ingestion API.
 *
 * Intensities (env INTENSITY=light|medium|heavy):
 *   light  → 10 VUs
 *   medium → 50 VUs
 *   heavy  → 100 VUs
 *
 * Usage:
 *   k6 run -e BASE_URL=http://localhost:8000 -e INTENSITY=medium \
 *     --summary-export ../../docs/experiments/results/<run_id>/k6-summary.json \
 *     batch_events.js
 */

import http from "k6/http";
import { check, sleep } from "k6";
import { Rate, Trend } from "k6/metrics";
import { uuidv4 } from "https://jslib.k6.io/k6-utils/1.4.0/index.js";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8000";
const INTENSITY = (__ENV.INTENSITY || "light").toLowerCase();
const PAGE_TYPE = __ENV.PAGE_TYPE || "product_detail";

const vuByIntensity = {
  light: 10,
  medium: 50,
  heavy: 100,
};

const targetVUs = vuByIntensity[INTENSITY] || vuByIntensity.light;

const errorRate = new Rate("batch_errors");
const batchDuration = new Trend("batch_duration_ms", true);

export const options = {
  scenarios: {
    api_stress: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: "30s", target: Math.max(1, Math.floor(targetVUs / 2)) },
        { duration: "1m", target: targetVUs },
        { duration: "3m", target: targetVUs },
        { duration: "30s", target: 0 },
      ],
      gracefulRampDown: "30s",
    },
  },
  thresholds: {
    // Soft for heavy; medium SLO is error < 1% (documented in EXPERIMENT_DESIGN).
    http_req_failed: INTENSITY === "heavy" ? ["rate<0.1"] : ["rate<0.01"],
    http_req_duration: ["p(95)<2000"],
  },
};

function buildBatch() {
  const now = Date.now();
  const sessionId = `sess_k6_${uuidv4()}`;
  const batchId = `batch_k6_${uuidv4()}`;
  const events = [];

  events.push({
    event_id: `evt_${uuidv4()}`,
    event_type: "page_view",
    timestamp: now,
  });

  for (let i = 0; i < 5; i++) {
    events.push({
      event_id: `evt_${uuidv4()}`,
      event_type: "mouse_move",
      timestamp: now + i,
      x_percent: 10 + (i * 15) % 80,
      y_percent: 20 + (i * 11) % 70,
      track_id: "product-main",
      track_type: "zone",
      track_zone: "content",
    });
  }

  events.push({
    event_id: `evt_${uuidv4()}`,
    event_type: "click",
    timestamp: now + 10,
    x_percent: 50,
    y_percent: 40,
    track_id: "add-to-cart-button",
    track_type: "button",
    track_zone: "content",
  });

  return {
    schema_version: "1.0",
    batch_id: batchId,
    client_timestamp: now,
    session: {
      session_id: sessionId,
      anonymous_user_id: `anon_k6_${__VU}`,
      device_type: "desktop",
      viewport_width: 1440,
      viewport_height: 900,
    },
    page: {
      page_url: `http://localhost:5173/products/demo-${__VU}`,
      page_type: PAGE_TYPE,
      referrer: "http://localhost:5173/products",
    },
    events,
  };
}

export default function () {
  const url = `${BASE_URL}/v1/events/batch`;
  const payload = JSON.stringify(buildBatch());
  const params = {
    headers: { "Content-Type": "application/json" },
    tags: { intensity: INTENSITY, page_type: PAGE_TYPE },
  };

  const started = Date.now();
  const res = http.post(url, payload, params);
  batchDuration.add(Date.now() - started);

  const ok = check(res, {
    "status is 2xx": (r) => r.status >= 200 && r.status < 300,
  });
  errorRate.add(!ok);

  sleep(0.2 + Math.random() * 0.3);
}
