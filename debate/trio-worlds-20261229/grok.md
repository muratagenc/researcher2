I'll start by reading the global rules and the design draft in context so the review is grounded in the actual researcher2 proposal.

The draft is in the repo; next I’ll inspect v1’s actual harness and the earlier design review so the critique is based on what the code does today.

The earlier trio files are empty, so this review stays independent. I’ll read the v1 harness, checks, and pipeline next to verify the draft’s baseline claims.

I’ll check which science packages are already on this machine and confirm a few v1 details, without installing anything.

Independent review of `debate/worlds-design-draft.md`, checked against researcher2 v1 (`harness.py`, `checks.py`, `pipeline.py`, tests). Engine installability here: [unverified] (nothing installed).

## 1. Open questions

**1. Domain or phenomenon.** File worlds under a domain; make the unit one closed comparison (device or reaction under stated conditions). A PCE number needs spectrum, absorption, recombination, and contacts together. Composing optics + transport + thermo in the first version creates join errors that look like new physics. Add phenomena as internal modules later, with a conservation ledger across joins.

**2. Universal laws / ledger.** Enforce on every result: finite numbers; every metric has a unit from a small SI table; fractions and probabilities in [0, 1]; absolute T, concentrations, densities, amounts ≥ 0; mass and charge balance when the ledger lists species in/out. Apply energy-out ≤ energy-in only when the ledger marks the system closed and lists every energy port. Apply Carnot only when the ledger declares a heat engine with Th and Tc. Skip per-band energy conservation (down-conversion moves energy across bands). Ledger: `{quantities: [{name, value, unit, role: in|out|state, species?, band?}], system: closed|open, bounds?: [{kind, inputs}]}`. Missing required ports fail the run.

**3. Tautological world.** Freeze world code, parameter schema, and calibration before the candidate is scored. `evaluate` may read only schema keys; extra keys fail. Calibration cases stay independent of the study baseline (textbook limit plus one held-out case). Code rejects undeclared parameters and arm-dependent branches. A candidate is only a change in physical inputs the frozen world already models.

**4. Engines.** First solar stack: numpy/scipy, a cited AM1.5G table, and a detailed-balance world (seconds of CPU). pvlib is useful for irradiance and spectrum after owner approval; it is a solar-resource library. solcore is the more relevant device engine; install friction [unverified]. First chemistry: ASE + xtb with hard atom caps; PySCF only for tiny molecules. Keep runs to a few CPU-minutes with a per-`evaluate` timeout, v1’s 5 seeds, and mesh/atom/basis caps in `world.json`. Jobs over the cap return `HYPOTHESIS_ONLY`. Whether pvlib, solcore, ASE, PySCF, or xtb install cleanly here: [unverified].

**5. EXTEND / pin.** EXTEND may add a mechanism, a parameter, or a wider range, and must add calibration at the new edge. Metric, laws, and parent constants stay as in the parent. Each study pins `world_id`, `vN`, content hash, engine package versions, and researcher2 code hash. `worlds/` is append-only.

**6. First version.** See section 3.

## 2. Top 3 ways this produces wrong science

**1. Circular worlds.** v1 already calibrates a per-study model to the cited best value (`checks.verdict`, 10% tolerance). The test fixture is `return params['eff']`. If the same team writes the world, the candidate, and `laws.py`, matching the baseline plus a candidate-only knob yields `CANDIDATE_BETTER_IN_MODEL` dressed as physics. **Fix:** ship human-authored seed worlds; freeze before scoring; schema-locked params; hold-out calibration; code-enforced laws.

**2. Wrong bound or wrong reference.** The draft law `PCE ≤ SQ 33.7% at 1.34 eV` would reject a real tandem record (this repo’s fixture uses 33.9% tandem). Carnot is the wrong PV bound. Matching a paper PCE that includes unmodeled losses forces fudge factors. The 33.7% figure depends on AM1.5 version and temperature; treat the slogan as [unverified] until the spectrum file and source table are pinned. **Fix:** calibration cases carry applicability tags (junction count, suns, spectrum id); SQ applies only to tagged single-junction 1-sun cases; the study’s claimed record is never the only calibration.

**3. Silent extrapolation and unit mistakes.** README ranges that code never enforces, wrapping pvlib as device physics, DFT outside the functional’s domain, and % vs fraction or eV vs nm produce confident false rankings. **Fix:** machine-readable ranges checked before the run; undeclared or mismatched units fail; engine worlds record the exact callable; if no accepted world covers the candidate’s physics, the verdict is `HYPOTHESIS_ONLY`.

## 3. Cut / missing

**Cut for researcher2.0:** team-written `laws.py`; EXTEND; composed phenomena; per-band energy checks; generic Carnot; metamorphic checks as a gate (keep one or two as diagnostics); the engine zoo; auto-accept of team-written worlds; chemistry engines if they threaten the CPU budget.

**Keep:** immutable world library; ledger with the safe checks; calibration gate; same `evaluate` for both arms; sandbox; version pin; report of world identity.

**Missing:** parameter schema; hold-out calibration; who may author and accept a world; engine version pins; provenance for AM1.5 and other reference data; team-call budget (v1 `max_team_calls` is 14); numpy/venv sandbox design (v1 forbids numpy); engine license notes; `HYPOTHESIS_ONLY` when the world cannot express the candidate.

v1 already keeps `model.py` under `runs/<id>/subproject/`. The draft’s “thrown away” means the model is unused later.

## 4. Verdict

**BUILD WITH CHANGES**

1. First worlds are human-authored seed worlds, including one single-junction detailed-balance PV world. Team-written worlds stay `candidate` until hold-out calibration and code law checks pass.
2. Freeze world + schema before scoring; the candidate may change only declared physical parameters.
3. Universal laws limited to the safe list in Q2; domain bounds tagged by applicability.
4. Calibration independent of the study baseline; pin spectrum and source for SQ-type cases.
5. researcher2.0: USE an accepted world, or `HYPOTHESIS_ONLY`.
6. Engines only after owner approval; start with numpy/scipy + cited spectral data; chemistry later with hard caps.
7. Pin world hash, engine versions, and code hash in the run manifest.
8. Raise or reallocate the team-call budget for the world-choice step.
