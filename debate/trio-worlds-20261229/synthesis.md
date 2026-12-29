# researcher2 simulated worlds: boss-trio round, 2026-12-29 (synthesis)

Answers: `claude.md` (Opus, no tools), `grok.md` (grok-4.7, read-only tools), `gemini.md` (gemini-4-carbon-high, no
tools, content inline), written independently. **Verdict: BUILD WITH CHANGES (3 of 3).**

## Agreed by all three (adopt)
1. **Unit = one domain/device world** (one closed comparison, e.g. a solar cell under stated conditions). No run-time
   composition of phenomenon worlds; shared math (detailed balance, transfer-matrix optics, constants) lives in
   code-owned, unit-tested helpers.
2. **Universal laws in code, only true invariants:** finite numbers; every metric has an SI unit from a code table;
   absolute T >= 0, concentrations/densities/amounts >= 0; energy fractions in [0, 1] (NOT quantum yields/EQE, which
   can exceed 1); atom and charge balance when species are listed; TOTAL energy out <= in for a closed system with
   all ports listed. NO per-wavelength energy checks (down/up-conversion move energy between bands). SQ/Carnot-type
   bounds only when the ledger declares their exact assumptions (single junction, 1 sun, spectrum id).
   Ledger blocks are mandatory per domain, so an empty ledger fails (not passes vacuously).
3. **Against the tautological world:** the world is accepted BEFORE the candidate exists, by a step blind to the
   candidate; parameters are schema-locked (evaluate() reads only declared keys, machine-readable ranges in
   world.json, checked before the run); every parameter the candidate changes must be moved by calibration cases;
   code runs a knob-sensitivity check; held-out calibration cases the world author did not see.
4. **Calibration data integrity:** values carry a fetched source (URL + quoted snippet) checked by code/audit, or
   come from code-owned reference implementations (e.g. the SQ curve). Grok + Gemini: ship curated seed worlds and
   seed calibration sets.
5. **Replace "gain > 2x seed spread"** (zero for deterministic solvers): gain must beat a model-uncertainty floor =
   numerical error (rerun at finer mesh / tighter tolerance; solver convergence asserted) + calibration residual
   (+ seed spread). Gemini's form: gain > 2*sqrt(s_seed^2 + s_num^2 + s_cal^2).
6. **Pin every study** to world name + vN + content hash + engine lockfile hash + researcher2 code hash; worlds/ is
   append-only.
7. **Cut EXTEND** for the first version (USE | NEW only), no phenomenon composition; metamorphic checks live in a
   domain's laws.py (as diagnostics), never as universal rules.
8. **Engines:** pvlib is the wrong first choice (irradiance/systems, not cells); for solar cells use own
   detailed-balance + transfer-matrix optics (tmm) with numpy/scipy; solcore (drift-diffusion) later, its license
   is LGPL -> only as an optional subprocess adapter. Licenses recorded per engine.
9. **Report wording:** "in world X vN, within its calibrated range", never an unqualified physical claim; a candidate
   the accepted worlds cannot express -> HYPOTHESIS_ONLY.

## Majority (adopt)
- **Chemistry engines later** (Claude, Grok); Gemini would ship ASE + xtb now. First version: solar only.
- **Team-written worlds stay "candidate"/"exploratory"** until held-out calibration + code laws pass (Grok, Gemini);
  a win on a freshly written own world is labelled exploratory.
- **Domain laws.py written by the team and audited** (Claude, Gemini); Grok would cut it -> keep, but it can only ADD
  checks on top of the code-owned universal laws.

## Single proposals (taken)
- Gemini: `validate_config(config)` for unphysical combinations (layers thinner than roughness, etc.).
- Grok: budget the extra team call for world choice; raise `max_team_calls`.
- Claude: registry hygiene (rejected worlds hidden from the USE menu; no near-duplicates).

## Packages (need the owner's yes before any download; PyPI metadata looked up 2026-12-29)
numpy 2.6.0 (16.4 MB, BSD), scipy 1.18.1 (35.3 MB, BSD), tmm 0.2.0 (0.3 MB, MIT), into a researcher2 venv
mounted read-only in the sandbox. Later, separately: solcore 5.10.1 (2.7 MB wheel, LGPL), chemistry engines.
