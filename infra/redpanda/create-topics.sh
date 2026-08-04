#!/bin/sh
# Bootstrap topics for local Layer 2 demo (raw + invalid).
set -eu

BROKERS="${REDPANDA_BROKERS:-redpanda:9092}"

rpk topic create clickstream.raw-events --brokers "$BROKERS" -p 3 -r 1 || true
rpk topic create clickstream.invalid-events --brokers "$BROKERS" -p 3 -r 1 || true
rpk topic list --brokers "$BROKERS"