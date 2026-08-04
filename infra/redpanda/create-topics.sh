#!/bin/sh
# Bootstrap Layer 3 topics: partitions=6, RF=1, retention 48h.
# Idempotent: create if missing, then alter config / add partitions.
set -eu

BROKERS="${REDPANDA_BROKERS:-redpanda:9092}"
PARTITIONS="${TOPIC_PARTITIONS:-6}"
RETENTION_MS="${TOPIC_RETENTION_MS:-172800000}"

ensure_topic() {
  topic="$1"
  rpk topic create "$topic" \
    --brokers "$BROKERS" \
    -p "$PARTITIONS" \
    -r 1 \
    || true

  # Current partition count from topic list (col2). Cannot decrease partitions.
  current="$(rpk topic list --brokers "$BROKERS" | awk -v t="$topic" '$1 == t { print $2; exit }')"
  if [ -n "${current:-}" ] && [ "$current" -lt "$PARTITIONS" ]; then
    to_add=$((PARTITIONS - current))
    rpk topic add-partitions "$topic" --brokers "$BROKERS" --num "$to_add" || true
  fi

  rpk topic alter-config "$topic" --brokers "$BROKERS" \
    --set "retention.ms=${RETENTION_MS}" \
    || true
}

ensure_topic "clickstream.raw-events"
ensure_topic "clickstream.invalid-events"

echo "=== topics ==="
rpk topic list --brokers "$BROKERS"
echo "=== raw-events describe ==="
rpk topic describe clickstream.raw-events --brokers "$BROKERS" || true
echo "=== invalid-events describe ==="
rpk topic describe clickstream.invalid-events --brokers "$BROKERS" || true
