#!/usr/bin/env bash
# Serve Qwen3.8-27B NVFP4 on one RTX 5090 32GB with the official vLLM recipe.
#
# Recipe source (2026-12-17):
#   https://recipes.vllm.ai/Qwen/Qwen3.8-27B?hardware=rtx_5090&variant=nvfp4
# Checkpoint: Inferact/Qwen3.8-27B-NVFP4 (NVFP4). Toolkit image vllm/vllm-openai:qwen38.
#
# Usage:
#   bash scripts/serve_qwen38_27b.sh
set -euo pipefail

IMAGE="${IMAGE:-vllm/vllm-openai:qwen38}"
MODEL="${MODEL:-Inferact/Qwen3.8-27B-NVFP4}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-32768}"
PORT="${PORT:-8000}"
HF_CACHE="${HF_CACHE:-$HOME/.cache/huggingface}"

exec docker run --gpus all --privileged --ipc=host --rm \
  -p "${PORT}:8000" \
  -v "${HF_CACHE}:/root/.cache/huggingface" \
  -e VLLM_USE_RUST_FRONTEND=1 \
  "${IMAGE}" "${MODEL}" \
  --max-model-len "${MAX_MODEL_LEN}" \
  --kv-cache-dtype fp8 \
  --enforce-eager \
  --tensor-parallel-size 1 \
  --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder \
  --reasoning-parser qwen3 \
  --mm-encoder-tp-mode data
