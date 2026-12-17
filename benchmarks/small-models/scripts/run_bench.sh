#!/usr/bin/env bash
# Run the 30-case benchmark (and optional concurrency test) against a served endpoint.
#
# For a local vLLM server, any non-empty dummy key works:
#   export BENCH_API_KEY=local
#   MODEL=thinkingmachines/Inkling-2-Mini LABEL=inkling2-mini-rtxpro6000 \
#     GPU_USD_HR=2.69 bash scripts/run_bench.sh
#
# It runs harness.py for the 30 fixed cases, then concurrency.py for saturated throughput
# and tail latency. Set RUN_CONCURRENCY=0 to skip the concurrency test.
#
# Concurrency estimates GPU cost per 1,000 requests from measured throughput:
#   gpu_usd_hr * 1000 * wall_s / (requests_ok * 3600)
# Multiply by 1 / combined-good-rate for cost per 1,000 good responses.
set -euo pipefail

: "${MODEL:?export MODEL=...}"

BASE_URL="${BASE_URL:-http://127.0.0.1:8000/v1}"
LABEL="${LABEL:-$(echo "${MODEL}" | tr '/:' '--')}"
OUT="${OUT:-results/${LABEL}.jsonl}"
EXTRA_JSON="${EXTRA_JSON:-{}}"
PRICES_IN="${PRICES_IN:-0}"
PRICES_OUT="${PRICES_OUT:-0}"
KEY_ENV="${KEY_ENV:-BENCH_API_KEY}"
if [ -z "${!KEY_ENV:-}" ]; then
  export BENCH_API_KEY="${BENCH_API_KEY:-local}"
  KEY_ENV="BENCH_API_KEY"
fi
RUN_CONCURRENCY="${RUN_CONCURRENCY:-1}"
CONCURRENCY="${CONCURRENCY:-8}"
DURATION="${DURATION:-30}"
GPU_USD_HR="${GPU_USD_HR:-0}"
CONCURRENCY_OUT="${CONCURRENCY_OUT:-results/concurrency-${LABEL}-c${CONCURRENCY}.json}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${SCRIPT_DIR}"

python3 harness.py \
  --base-url "${BASE_URL}" \
  --key-env "${KEY_ENV}" \
  --model "${MODEL}" \
  --label "${LABEL}" \
  --prices-in "${PRICES_IN}" \
  --prices-out "${PRICES_OUT}" \
  --extra-json "${EXTRA_JSON}" \
  --out "${OUT}" \
  "$@"

if [ "${RUN_CONCURRENCY}" = "1" ]; then
  python3 concurrency.py \
    --base-url "${BASE_URL}" \
    --key-env "${KEY_ENV}" \
    --model "${MODEL}" \
    --extra-json "${EXTRA_JSON}" \
    --concurrency "${CONCURRENCY}" \
    --duration "${DURATION}" \
    --gpu-usd-hr "${GPU_USD_HR}" \
    --out "${CONCURRENCY_OUT}"
fi

echo "Next: write judgments/${LABEL}.json from the outputs, then run python3 analyze.py"
