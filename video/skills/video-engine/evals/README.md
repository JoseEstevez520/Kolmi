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

`run.mjs` (needs `NEBIUS_API_KEY`, or `EVAL_BASE_URL`/`EVAL_MODEL`/key for another endpoint) runs two parts without an agent harness, with
DeepSeek V4.1 Flash, on 2026-12-18; results are in `results-*.json`:

- **Activation (a proxy).** A model is shown the two skill descriptions among eight others and asked which it would load first, 3 times per
  prompt: **20 of 20** prompts behave as expected (threshold 0.5). It is a proxy: no agent loaded the skill from disk.
- **Case 1, a plan from three arms (3 runs each):** SKILL.md alone 0/3 valid with two screens (the skill points to the catalogue and does not
  carry it, which is why step 0 now says to read it); SKILL.md plus the catalogue 2/3; the catalogue alone 1/3. Three runs do not separate the last two.

**Not run:** cases 2 (add a chemistry set) and 3 (restyle with the dark theme): they need an agent that edits the repo and runs `npm test`;
the assertions are covered by the package's own tests (`registry`, `theme`) and were not graded against an agent. The with/without-skill
comparison on those, and a real trigger test with an agent that loads skills from disk, are still to do.

Running them found the skill out of date with the engine (elastic-ui parts, a light theme file that does not exist); that was fixed first.
