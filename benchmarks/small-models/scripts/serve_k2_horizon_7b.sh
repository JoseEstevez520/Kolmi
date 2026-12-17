#!/usr/bin/env bash
# Serve IFM/K2-Horizon-7B (BF16, dense 7B / 9B stored) on one GPU with the official vLLM recipe.
#
# Recipe source (2026-12-17):
#   https://recipes.vllm.ai/IFM/K2-Horizon-7B
# Recipe verified on H200; the model guide lists 22GB minimum BF16 VRAM, so an RTX 5090 32GB
# should fit at a bounded context. The recipe does not set --max-model-len (model supports 512K);
# we cap it at 32768 by default so KV cache fits 32GB. Raise it on larger cards if needed.
# The model's thinking selector is high/medium/low (default high); no verified off switch in
# the recipe, so expect some reasoning tokens.
#
# Usage:
#   bash scripts/serve_k2_horizon_7b.sh
#   MAX_MODEL_LEN=131072 bash scripts/serve_k2_horizon_7b.sh
set -euo pipefail

IMAGE="${IMAGE:-vllm/vllm-openai:latest}"
MODEL="${MODEL:-IFM/K2-Horizon-7B}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-32768}"
PORT="${PORT:-8000}"
HF_CACHE="${HF_CACHE:-$HOME/.cache/huggingface}"

exec docker run --gpus all --privileged --ipc=host --rm \
  -p "${PORT}:8000" \
  -v "${HF_CACHE}:/root/.cache/huggingface" \
  "${IMAGE}" "${MODEL}" \
  --trust-remote-code \
  --chat-template-content-format string \
  --dtype bfloat16 \
  --tensor-parallel-size 1 \
  --max-model-len "${MAX_MODEL_LEN}" \
  --reasoning-parser k2_horizon \
  --enable-auto-tool-choice \
  --tool-call-parser k2_horizon
