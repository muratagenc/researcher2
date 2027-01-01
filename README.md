# researcher_v2

(Renamed from researcher2 on 2027-01-01: versions are now named researcher_v2, researcher_v3, ... The old
GitHub URL redirects here. Code is unchanged; it still reads ~/.config/researcher2, a link to ~/.config/researcher_v2.)

A research orchestrator (MIT). Give it a goal, for example "find a new high-efficiency solar cell material or
structure", and it runs one honest study loop with a multi-model debate team:

1. **Plan** (team): the one metric that matters, search queries, whether a small offline model can test it.
2. **Search** (code): recent papers from OpenAlex and arXiv (no keys), deduplicated, retracted works dropped,
   numbered S1..Sn. Raw answers are cached in the run folder, so a resumed run uses the same evidence.
3. **State of the art** (team, checked by code): the best reported value must be quoted from a cited abstract;
   unknown source ids and numbers without a source are sent back once for correction, and flagged in the report.
4. **Candidates** (team): up to 5 new ideas, ranked (brainstorm mode when the team offers it).
5. **Novelty** (code): a fresh search with the top candidate's key terms; close matches mark it "possibly known".
6. **Test model** (team writes it, code runs it): `model.py` with `evaluate(params, seed)`; baseline and candidate
   go through the same function. Standard library only, size-capped, audited by a separate team call BEFORE it
   runs, then run by the researcher's own harness in a sandbox without network, with CPU and file limits.
7. **Verdict** (code): `UNCALIBRATED` unless the model reproduces the verified reported baseline (10%);
   `CANDIDATE_BETTER_IN_MODEL` only if the gain beats twice the seed spread; otherwise `NO_EVIDENCE`.
   `HYPOTHESIS_ONLY` when the goal cannot be tested by a small model.
8. **REPORT.md** (code): every number copied from the step files.

The team is text-only: it never runs code or writes files the researcher uses. Every step is saved
(`runs/<id>/steps/*.json`, `manifest.json`), so `resume` continues where a run stopped; budgets
(`max_team_calls`, `budget_hours`) stop a run with a partial report.

## Use

    python3 -m researcher run "GOAL" [--budget-hours 4] [--max-team-calls 14]
    python3 -m researcher resume runs/<id>
    python3 -m researcher show runs/<id>

Team: any debate command that takes `<folder> --ask @brief --rounds N --consensus --json` and prints a JSON result
with a `consensus` field. Set `team_cmd` in `~/.config/researcher2/config.json` (or `RESEARCHER_TEAM_CMD`).
Optional `notify_cmd` gets the report path and the outcome. The model run needs a sandbox (bubblewrap via the
local adapter); without one the model is never run.

## Limits (read before trusting a result)

Abstract-level review only (full papers are not read). A model win is a result of a simplified model, not a
measurement. Novelty is checked against two free indexes only.

Tests: `python3 -m unittest discover -s tests` (no network, fake team).

## Simulated-world testing (researcher2)

With `world_cmd` set (local config, e.g. `["ai-simworld"]`), the team does not write its own model. It writes one
config for the baseline (the newest certified record) and one for EVERY candidate in the schema of an
[ai-simworld](https://github.com/muratagenc/ai-simworld) world, with every cost explicit. An independent audit checks
the configs before any result is shown (one fix round after a problem). The world's error on the baseline sets the
gain floor: a candidate counts as better only if gain > max(2 x calibration error, 0.5 points). The report lists all
candidates and every brainstormed idea.
