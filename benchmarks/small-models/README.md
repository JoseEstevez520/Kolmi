# Small-model benchmark for Kolmi's two fast features

Which self-hostable model gives the most good answers per dollar of compute for the AI in a
note (Ctrl/Cmd+Enter) and Curio (explain a selection)? This directory holds the fixed cases,
the exact Kolmi prompts, code checks, a streaming OpenAI-compatible harness, raw outputs,
judgments, the analysis and the scripts for the runs that still need a login or a GPU.

**Status (2026-12-17):**

- Measured on the official Nebius API: DeepSeek V4.1 Flash 1017 (quality reference only)
  and Qwen3.8-27B (a model that fits one RTX 5090 32GB with its NVFP4 vLLM recipe).
- Pending: Inkling 2 Mini (Tinker login / single GPU), K2-Horizon-7B (single GPU), and
  self-hosted/concurrency numbers for all three. See [Pending runs and exact costs](#pending-runs-and-exact-costs).
- No GPU was rented and no real money was spent for this round; only existing Nebius API
  quota was used.

## Files

| File | Purpose |
|---|---|
| `rubric.md` | Criteria written before measuring; code-checkable vs judgment parts and cost formulas. |
| `cases.json` | 30 fixed invented cases: 15 note (`%%ask`/`%%complete`), 8 glance (`reader`), 7 detail (`reader_detail` with fixed glance history), mixed English/Spanish. |
| `kolmi_prompts.py` | Loads the product's `backend/app/agents/prompts.py` and OpenUI parser with small stubs and builds the exact system/user messages. |
| `checks.py` | Code checks from the rubric, including the product's own OpenUI catalogue validation and Artifact brief rules. |
| `harness.py` | Stdlib-only streaming runner for any OpenAI-compatible `/chat/completions` endpoint. Loads keys from an env file or env var without printing them. |
| `concurrency.py` | N-worker throughput, tail latency and cost-per-1,000-requests measurement against a served endpoint. |
| `analyze.py` | Combines JSONL rows, judgments and prices into `results/summary.json` and `results/summary.md`. |
| `results/` | Raw JSONL outputs, run metadata, and the generated summary. |
| `judgments/` | Per-case judgment (`judgment_good` and reason) for each run. |
| `scripts/` | Tinker run, vLLM serve scripts for the three self-host candidates, and a generic served-endpoint benchmark wrapper. |

## What is measured

- **Exact prompts.** `kolmi_prompts.py` imports the product's own `prompts.py` and mirrors
  the user message built by `actions/chat.py`: no page tree, no timetable, no web-search tool,
  and no tools in the request. `Today` is frozen to `Thursday, 2026-12-17` /
  `Jueves, 2026-12-17`. Note mode gets subject, note and question; reader detail gets the
  fixed glance as history plus the passage.
- **Request settings.** `temperature=0.2`, `stream=true`, `max_tokens=2048`, usage requested
  in the stream. DeepSeek used `reasoning_effort: "none"`; Qwen used
  `chat_template_kwargs: {"enable_thinking": false}`. Both reported zero reasoning tokens in
  these runs.
- **Raw first response.** Outputs are what the model returned in one streamed response.
  The product's one-shot `mend_pieces` repair pass for an invalid OpenUI piece is **not**
  simulated, and neither are tool calls. A broken piece therefore fails the code check here
  even if the live app might mend it.
- **Case metadata correction.** `note-complete-http-cache-status` originally had
  `language: "en"` while its note text is Spanish. It was corrected to `es` and that single
  case was rerun for both API models; the JSONL files have 30 rows each with the rerun row
  merged in. The rubric was not changed after measuring.

## Scoring

A case is **code pass** when every check in `checks.py` passes (request finished with
`finish_reason: stop`, length limit, marker/format, pieces parse against the product
catalogue, Artifact has a brief and no `piece`, per-case must-include/must-not-include facts).
**Judged good** is the reviewer's verdict on the judgment criteria in `rubric.md`
(correctness, no invented APIs/references/values, fits the passage, builds on the glance, is
not filler). **Combined good** requires both. One reviewer (the agent) read all 30 outputs per
run in one pass on 2026-12-17; reasons are in `judgments/`.

## Measured results (Nebius API, 2026-12-17)

Full tables and failure lists: `results/summary.md`. Generated summary: `results/summary.json`.

| Run | Code pass | Judged good | Combined good | Prompt tok | Completion tok | TTFT median | Decode median | $/1k responses | $/1k good responses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 (reference) | 28/30 (93.3%) | 28/30 (93.3%) | 26/30 (86.7%) | 58,363 | 7,038 | 0.335 s | 85.5 tok/s | $0.8652 | $0.9983 |
| Qwen3.8-27B | 22/30 (73.3%) | 23/30 (76.7%) | 18/30 (60.0%) | 59,307 | 7,613 | 0.285 s | 608.8 tok/s | $1.6509 | $2.7515 |

Costs are list-price equivalents of the measured 30-case token totals, not an invoice. DeepSeek
was priced at $0.30/M input and $1.20/M output; Qwen at $0.45/M input and $3.00/M output (prices
recorded in each `results/*.meta.json`). Cost per 1,000 responses = batch cost × 1,000 / 30;
cost per 1,000 good responses = batch cost × 1,000 / combined-good count.

Per feature (median):

| Run | Note good | Glance good | Detail good | Note decode | Glance decode | Detail decode |
|---|---:|---:|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | 13/15 | 8/8 | 5/7 | 80.1 tok/s | 107.5 tok/s | 82.1 tok/s |
| Qwen3.8-27B | 10/15 | 7/8 | 1/7 | 584.0 tok/s | 570.9 tok/s | 670.1 tok/s |

What the failures say:

- **DeepSeek (reference):** 2 invalid pieces (wrong `Area` color argument `"column"` in two
  detail answers) and 2 judgment errors (invented `lazy` Vue watch option; false claim that
  nested refs in `reactive` need `.value`). Everything else passed and read well.
- **Qwen3.8-27B:** 8 code failures, mostly OpenUI syntax (named/keyword arguments, missing
  argument quoting or bracket) plus `%%ask` instead of `%%complete` and inline backticks in a
  glance. Among auto-passed answers, 4 judgment failures: wrong amend figure (says commit A's
  changes are folded in), a fabricated Wikimedia Commons image credit, and two detail answers
  that repeat the glance at the open (one verbatim). Its one bright spot is speed: decode is
  ~6-7× DeepSeek's in this API sample. For a self-hosted model that fits one consumer GPU,
  raw reliability on these structured pieces is the main risk.
- **Why DeepSeek is only a reference:** it is a 552B-total / 16B-active MoE. It does not fit
  a single GPU and is not a self-host candidate here; it marks the quality ceiling.

API TTFT/decode includes network and shared-service batching, so it is not a single-GPU
measurement. Self-host throughput and concurrency are still pending.

## Recommendation (what the evidence supports now)

The question is which **self-hostable** model gives the most quality per dollar of compute.

- **Lead candidate to measure: Inkling 2 Mini.** Apache 2.0, 26B total / 5.4B active per
  token (including its three loop passes), single checkpoint ~20 GB in NVFP4/MXFP8, 32GB+
  VRAM recommended, vLLM recipe on a single
  GPU, and a free Tinker tier (64K, rate-limited) for a zero-cost quality check. That profile
  is the best fit for a class-sized, cost-sensitive single-GPU deployment **if** its measured
  good rate holds up. It has no full thinking-off switch (effort `none` is lowest and can
  still reason), so its measured output tokens and latency must include that cost.
- **Measured single-GPU baseline: Qwen3.8-27B.** Its NVFP4 recipe runs on one RTX 5090 32GB.
  Measured quality is 18/30 combined good (60%) raw, with detail mode only 1/7, so it is not
  a drop-in for the fast features without a repair pass or fine-tune; its API speed is high
  but self-host throughput is pending.
- **Cheap 7B challenger to measure: K2-Horizon-7B.** Dense 7B (9B stored), BF16 minimum
  22 GB, fits a 32GB card at a capped context. Lower expected latency/cost per token; quality
  unknown.
- **Decision rule for the pending runs:** pick the model with the lowest
  `GPU $/h × 1000 × avg_good_request_seconds / 3600` (equivalently lowest cost per 1,000
  combined-good responses at the measured good rate). If Inkling 2 Mini matches or beats
  Qwen3.8-27B's good rate on a single GPU, it is the recommendation; if not, compare Qwen
  with `mend_pieces` enabled and K2-Horizon-7B on the same 30 cases before committing.

## Pending runs and exact costs

Prices and rates are snapshots from 2026-12-17. Rental budgets assume **2 hours per model**
(model download/load, 30-case run, 30-second 8-worker concurrency test, teardown). They exclude
RunPod storage/network fees, which depend on the account and volume.

| What | Provider / hardware | Login or prerequisite | Time × rate | Exact cost |
|---|---|---|---|---:|
| Inkling 2 Mini quality (free tier) | Tinker (Thinking Machines), OpenAI-compatible Serving endpoint | Jose logs into Tinker Console, creates `TINKER_API_KEY`, and has a positive prepaid balance (free tier is rate-limited; exact minimum balance is not published, check Billing; accept Serving Addendum if using Serving). Verify the free ID `thinkingmachines/Inkling-2-Mini:peft:65536:free` is accepted on the Serving endpoint; if not, use the free sampling SDK or the paid Serving ID below. | 30 cases, 64K context | **$0.00** tokens |
| Inkling 2 Mini paid fallback (if free ID is refused on Serving) | Tinker Serving, `thinkingmachines/Inkling-2-Mini:peft:262144:serving` | Same Tinker login/API key | ~0.06M input + 0.01–0.10M output tokens (can reason even at `none`) | **≈ $0.01–$0.06** at $0.15/M prefill, $0.50/M sample |
| Inkling 2 Mini self-host (recommended faithful recipe) | RunPod RTX PRO 6000 96GB | RunPod account + payment authorization | 2 h × $2.69/h | **$5.38** |
| Inkling 2 Mini self-host (budget option, unverified fit) | RunPod RTX 5090 32GB with `MAX_MODEL_LEN=32768` | RunPod account + payment authorization | 2 h × $1.39/h | **$2.78** |
| Qwen3.8-27B self-host (NVFP4 recipe verified for 5090) | RunPod RTX 5090 32GB | RunPod account + payment authorization | 2 h × $1.39/h | **$2.78** |
| K2-Horizon-7B self-host (BF16, ≥22GB guide minimum; recipe verified on H200) | RunPod RTX 5090 32GB with capped `MAX_MODEL_LEN` | RunPod account + payment authorization | 2 h × $1.39/h | **$2.78** |
| K2-Horizon-7B safer alternative | RunPod H100 80GB | RunPod account + payment authorization | 2 h × $2.89/h | **$5.78** |
| Colab alternative (Qwen or K2, if runtime fits) | Google Colab under Jose's Google AI Pro plan, 200 compute units/month | Jose logs into Colab with the Google AI Pro account and checks available GPU and units per hour | 0 incremental USD within subscription; consumes units | **$0.00 extra**, exact unit use to confirm after login |

**Budget summary:** Tinker free run is **$0**. Renting all three models for 2 hours on the
recommended GPUs is **$5.38 + $2.78 + $2.78 = $10.94**; if Inkling 2 Mini fits the 32GB 5090,
the total is **$8.34**. Do not rent until Jose has authorized the RunPod spend; the Tinker-free
Inkling check and Colab login cost nothing extra and can run first.

Pending commands (run from `benchmarks/small-models/` after starting the relevant server in
another terminal):

```bash
# Tinker free tier (needs TINKER_API_KEY and positive prepaid balance)
bash scripts/run_tinker.sh

# GPU: start one server, then benchmark + concurrency (dummy key works for local vLLM)
bash scripts/serve_inkling2_mini.sh   # or serve_qwen38_27b.sh / serve_k2_horizon_7b.sh
export BENCH_API_KEY=local
MODEL=thinkingmachines/Inkling-2-Mini LABEL=inkling2-mini-rtxpro6000 \
  EXTRA_JSON='{"chat_template_kwargs":{"reasoning_effort":"none"}}' \
  GPU_USD_HR=2.69 bash scripts/run_bench.sh

MODEL=Inferact/Qwen3.8-27B-NVFP4 LABEL=qwen38-27b-rtx5090 \
  EXTRA_JSON='{"chat_template_kwargs":{"enable_thinking":false}}' \
  GPU_USD_HR=1.39 bash scripts/run_bench.sh

MODEL=IFM/K2-Horizon-7B LABEL=k2-horizon-7b-rtx5090 \
  GPU_USD_HR=1.39 bash scripts/run_bench.sh
```

`run_bench.sh` writes `results/<label>.jsonl`, `results/<label>.meta.json` and
`results/concurrency-<label>-c8.json`. Read the 30 outputs, write
`judgments/<label>.json` with `judgment_good` and a reason per case, then run
`python3 analyze.py` to add the run to the summary. For Inkling at `none` effort, note that
reasoning may still appear in `reasoning_tokens`; the harness reports it separately.

## Multi-LoRA: one base, several feature adapters

If the two features eventually want separate fine-tunes, vLLM can serve one base checkpoint
and multiple LoRA adapters in the same process instead of renting a GPU per fine-tune:
`vllm serve <base> --enable-lora --lora-modules note=<adapter-dir> curio=<adapter-dir>
--max-loras 2 --max-lora-rank <rank>`. The sampler loads the base once and switches or
batches adapters per request; OpenAI-compatible clients select an adapter with the `model`
field (`"note"` or `"curio"`). `--max-loras` bounds how many adapters can be active in one
batch (and how much adapter memory is reserved on GPU); `--max-cpu-loras` caches additional
adapters in CPU memory.

Caveats: each active slot consumes GPU memory and batching slots, so set `--max-loras` to the
number of adapters you really serve concurrently; speculative decoding and LoRA have known
incompatibilities/bugs in vLLM (for example n-gram speculative decoding crashes with LoRA and
speculative logits routing can ignore or leak adapters), so the Inkling recipe's DSpark
speculative decoding should not be combined with multi-LoRA without testing; and NVFP4 base +
LoRA support must be checked for the chosen checkpoint. Sources:
[vLLM LoRA docs](https://docs.vllm.ai/en/latest/features/lora/) and
[vLLM multi-LoRA blog](https://vllm.ai/blog/2026-02-26-multi-lora).

Tinker Serving also runs each served checkpoint as a LoRA on the shared base model, which is
why a Tinker checkpoint ID is a base ID plus a `tinker://...` adapter path; that is separate
from self-hosted multi-LoRA but the same idea.

## Reproduce the measured API runs

From `benchmarks/small-models/` (Python 3.12 stdlib only):

```bash
python3 harness.py --env-file /path/to/nebius.env --key-env NEBIUS_API_KEY \
  --base-url https://api.tokenfactory.nebius.com/v1 \
  --model deepseek-ai/DeepSeek-V4.1-Flash-1017 \
  --label deepseek-v4.1-flash-1017-nebius --prices-in 0.30 --prices-out 1.20 \
  --extra-json '{"reasoning_effort":"none"}' \
  --out results/deepseek-v4.1-flash-1017-nebius.jsonl --timeout 90

python3 harness.py --env-file /path/to/nebius.env --key-env NEBIUS_API_KEY \
  --base-url https://api.tokenfactory.nebius.com/v1 \
  --model Qwen/Qwen3.8-27B \
  --label qwen38-27b-nebius --prices-in 0.45 --prices-out 3.00 \
  --extra-json '{"chat_template_kwargs":{"enable_thinking":false}}' \
  --out results/qwen38-27b-nebius.jsonl --timeout 120

python3 analyze.py
```

Never put keys in the repo; keep them in an env file or environment variable outside the
working tree.

## Sources checked (2026-12-17)

- Nebius Token Factory API and model prices: `https://api.tokenfactory.nebius.com/v1`
  (prices recorded in the run metadata; models DeepSeek-V4.1-Flash-1017 and Qwen3.8-27B).
- vLLM recipes: [Inkling-2-Mini](https://recipes.vllm.ai/thinkingmachines/Inkling-2-Mini),
  [Qwen3.8-27B on RTX 5090 NVFP4](https://recipes.vllm.ai/Qwen/Qwen3.8-27B?hardware=rtx_5090&variant=nvfp4),
  [K2-Horizon-7B](https://recipes.vllm.ai/IFM/K2-Horizon-7B).
- [Inkling 2 Mini model card](https://thinkingmachines.ai/model-card/inkling-2-mini/)
  (Apache 2.0, 26B total / 3.5B active per pass, 5.4B active including loop passes, multimodal).
- Tinker docs: [Models & Pricing](https://tinker-docs.thinkingmachines.ai/tinker/models/models_and_pricing/)
  (free ID `thinkingmachines/Inkling-2-Mini:peft:65536:free`, 64K, rate limits, positive
  prepaid balance; paid Serving ID `...:peft:262144:serving` at $0.15/$0.50),
  [Serving quickstart](https://tinker-docs.thinkingmachines.ai/tinker/serving/quickstart/)
  (base URL `https://serving.thinkingmachines.dev/prod/oai/api/v1`),
  [Serving features](https://tinker-docs.thinkingmachines.ai/tinker/serving/features/)
  (Inkling 2 Mini cannot turn reasoning fully off; `none` is lowest and it can still reason).
- [RunPod pricing](https://www.runpod.io/pricing) snapshot: RTX 5090 32GB $1.39/h,
  RTX PRO 6000 96GB $2.69/h, A100 80GB $2.19/h, H100 80GB $2.89/h.
- [vLLM LoRA](https://docs.vllm.ai/en/latest/features/lora/) and
  [vLLM multi-LoRA](https://vllm.ai/blog/2026-02-26-multi-lora) for the adapter-serving notes;
  vLLM issue tracker for speculative-decoding + LoRA caveats.
