# Evals

Two things are measured, the way `agentskills.io` recommends: does the skill trigger when it
should (activation), and does it produce a better result than no skill (output quality).

## Files

- `cases.json` — 3 real cases (make a video, create a set, change the theme), each with a prompt,
  expected output and assertions. The assertions are the objective checks; the registry contract,
  the validator and the theme test already automate most of them, so "pass" is mostly
  "the agent's plan validates" and "npm test passes".
- `activation-prompts.json` — 20 prompts, 10 that should trigger the skill and 10 that should
  not. The negatives are near-misses ("add a chart component to elastic-ui", "render this
  Remotion video") that share keywords but need a different skill or none.

## Method

- **Activation.** Run each prompt with the skill installed and record whether `SKILL.md` was
  consulted. A prompt passes when `should_trigger` matches whether it triggered. Run each 3 times
  and take the trigger rate (threshold 0.5). Test with every model you intend to use — the
  intended models here are DeepSeek and the Claude-family models.
- **Output quality.** Run each case twice, once with the skill and once without (clean context
  each time), and grade the assertions. Record `total_tokens` and `duration_ms` for each run.
  The skill's and the catalogue's own tokens count in the with-skill cost — a skill that fixes
  plans but triples tokens is a different trade-off than one that is both better and cheaper.

## What has been run

Not run yet: these evals need a model agent with the skill installed, and no model run was
performed for this draft. The assertions in `cases.json` are already covered by the package's
own tests (`npm test`), which the "create a set" and "change the theme" cases reuse — so the
output-quality grading is partly automatable, but the activation prompts and the with/without
comparison have not been executed. Run them before claiming the skill is calibrated.
