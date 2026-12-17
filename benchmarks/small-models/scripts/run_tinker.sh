#!/usr/bin/env bash
# Run the 30 benchmark cases against Tinker's OpenAI-compatible endpoint.
#
# Tinker Serving docs (2026-12-17):
#   base URL:  https://serving.thinkingmachines.dev/prod/oai/api/v1
#   auth:      TINKER_API_KEY
#   free tier: thinkingmachines/Inkling-2-Mini:peft:65536:free (64K, rate-limited, $0)
#              Free training/sampling requires a positive prepaid balance in Billing.
#              The docs list the free ID under Training (Tinker SDK); the Serving table
#              lists paid IDs such as thinkingmachines/Inkling-2-Mini:peft:262144:serving
#              ($0.15/$0.50 per 1M). Verify the free ID on this endpoint after login; if it
#              returns 4xx, use the paid serving ID with PRICES_IN=0.15 PRICES_OUT=0.50
#              (the 30-case batch costs roughly 1-2 cents at list price) or run the free
#              sampling API through the Tinker SDK.
#
# Requirements: export TINKER_API_KEY=... (never commit it), and a positive prepaid balance
# for the free tier. Then:
#   bash scripts/run_tinker.sh
#   TINKER_MODEL=thinkingmachines/Inkling-2-Mini:peft:262144:serving \
#     PRICES_IN=0.15 PRICES_OUT=0.50 LABEL=inkling2-mini-tinker-serving \
#     bash scripts/run_tinker.sh
set -euo pipefail

: "${TINKER_API_KEY:?export TINKER_API_KEY before running}"

BASE_URL="${TINKER_BASE_URL:-https://serving.thinkingmachines.dev/prod/oai/api/v1}"
MODEL="${TINKER_MODEL:-thinkingmachines/Inkling-2-Mini:peft:65536:free}"
LABEL="${LABEL:-inkling2-mini-tinker-free}"
OUT="${OUT:-results/${LABEL}.jsonl}"
PRICES_IN="${PRICES_IN:-0}"
PRICES_OUT="${PRICES_OUT:-0}"
# Inkling 2 Mini has no full thinking-off switch; "none" is its lowest effort level.
if [ -z "${EXTRA_JSON:-}" ]; then
  EXTRA_JSON='{"reasoning_effort":"none"}'
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${SCRIPT_DIR}"

exec python3 harness.py \
  --base-url "${BASE_URL}" \
  --key-env TINKER_API_KEY \
  --model "${MODEL}" \
  --label "${LABEL}" \
  --prices-in "${PRICES_IN}" \
  --prices-out "${PRICES_OUT}" \
  --extra-json "${EXTRA_JSON}" \
  --out "${OUT}" \
  "$@"
