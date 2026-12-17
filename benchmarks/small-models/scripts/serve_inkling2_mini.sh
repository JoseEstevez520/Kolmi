#!/usr/bin/env bash
# Serve thinkingmachines/Inkling-2-Mini with the official vLLM recipe (single GPU).
#
# Recipe source (2026-12-17):
#   https://recipes.vllm.ai/thinkingmachines/Inkling-2-Mini
# Verified by the publisher on H100/H200/B200/GB200/B300/GB300/DGX Spark; 32GB+ VRAM recommended.
# The recipe uses 262144 max-model-len; on a 32GB card lower MAX_MODEL_LEN (e.g. 32768) if KV
# cache does not fit.
#
# Usage:
#   bash scripts/serve_inkling2_mini.sh
#   MAX_MODEL_LEN=32768 bash scripts/serve_inkling2_mini.sh
set -euo pipefail

IMAGE="${IMAGE:-vllm/vllm-openai:nightly}"
MODEL="${MODEL:-thinkingmachines/Inkling-2-Mini}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-262144}"
PORT="${PORT:-8000}"
HF_CACHE="${HF_CACHE:-$HOME/.cache/huggingface}"

exec docker run --gpus all --privileged --ipc=host --rm \
  -p "${PORT}:8000" \
  -v "${HF_CACHE}:/root/.cache/huggingface" \
  "${IMAGE}" "${MODEL}" \
  --tensor-parallel-size 1 \
  --max-model-len "${MAX_MODEL_LEN}" \
  --reasoning-parser inkling \
  --speculative-config '{"method":"dspark","num_speculative_tokens":7,"draft_sample_method":"probabilistic"}'
