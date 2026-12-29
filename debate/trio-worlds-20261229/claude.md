# Review: researcher2 simulated worlds

## 1. Open questions

**Q1. Domain or phenomenon?** Make the domain world the accepted, versioned unit. Build it from shared phenomenon modules: optics/TMM, detailed balance, Arrhenius kinetics, ideal-gas thermodynamics. These modules are code-owned, unit-tested library functions, not worlds. Composing phenomenon worlds at run time puts the coupling (optical generation feeding transport, for example) outside any calibration, and coupling is where the errors hide.

**Q2. Which universal laws are safe?** These are safe to enforce generically:
- finite numbers
- declared SI units
- fractions and probabilities in [0, 1]
- non-negative concentrations, densities and absolute temperatures
- elemental mass and charge balance, when species are listed
- total energy out ≤ energy in

Do **not** enforce per-wavelength energy or photon-number balance generically. Down-conversion, fluorescence and upconversion move energy between bands, and multiple-exciton generation breaks one-photon-one-electron. Do not apply the SQ or Carnot bound unless the ledger declares its exact assumptions (single junction, 1 sun, no concentration, radiative limit). Otherwise tandem and concentrator studies raise false alarms.

Suggested ledger format: `{"quantity": {"value", "unit", "role": in|out|bound, "scope": total|band:[a,b]}, "species": {name: {"in","out"}}, "assumptions": [...]}`.

**Q3. The tautological world.** The order of steps is the fix. The world must be **accepted before the candidate is written**, by a step that sees only the domain question, not the candidate idea. Two more rules:
- Every parameter the candidate changes must already exist in the README with a valid range.
- Every such parameter must be exercised by at least one calibration case. A knob that no calibration case moves gets rejected as "uncalibrated".

Add a code check: perturb each knob ±10% across the calibration set. A knob with zero effect on calibration but a large effect on the metric is flagged.

**Q4. Engines.**
- Solar: solcore (detailed balance, TMM, drift-diffusion; [unverified] whether its compiled parts build cleanly) or the lighter `tmm` package plus our own detailed-balance code. pvlib models systems and irradiance, not devices, so it is the wrong first choice for cell ideas.
- Chemistry: ASE as glue, xtb or tblite for screening, PySCF for small-molecule checks.
- To stay within a few CPU-minutes: per-engine caps (atom count, basis set, k-points), a hard wall-clock timeout, and a result cache keyed by a hash of the inputs. Use xtb to screen and PySCF only to confirm on the top few.

**Q5. EXTEND.** EXTEND may only:
- add parameters whose defaults reproduce the parent exactly; or
- widen ranges, with new calibration cases inside the widened range.

EXTEND may never change existing equations or constants; that requires NEW. The gate re-runs the parent's calibration and the stored outputs of earlier studies, and the results must be identical. Each study pins `world@vN` plus a content hash plus a venv lockfile hash.

**Q6. What to cut.** See section 3.

## 2. Top 3 risks of wrong science

**1. Deterministic engines make the gain test meaningless.** In v1 a candidate wins if its gain exceeds 2× the seed spread. Engines and most physics worlds are deterministic, so the seed spread is 0 and any gain of 1e-12 passes. Numerical noise (SCF tolerance, mesh size) then reads as a real effect.
- **Fix:** replace seed spread with a model-uncertainty floor. Gain must exceed the larger of:
  - the change in the result between two convergence levels (mesh/basis ×2, tighter tolerance);
  - the difference between two independent worlds or levels of theory, where both exist;
  - the calibration residual.

**2. Passing the law checks gets mistaken for being right.** The bounds only rule out impossible results. A world can satisfy SQ and still be off by 5 absolute points. A world calibrated on one or two points (the SQ peak plus one record cell) is being extrapolated everywhere else.
- **Fix:** require at least 3 calibration cases spread across the valid range, plus held-out cases the team did not choose. Code should pick these from a source-backed list; values the model recalls from memory are not acceptable as sources. The verdict applies only inside the calibrated region.
- The report must say "in world X vN, within its calibrated range". It must not phrase the result as a real-world claim.

**3. The calibration data can be wrong.** If the team writes `calibration.json` from memory, a wrong "certified record" makes a wrong world look validated.
- **Fix:** every calibration value carries a source fetched during the run (URL plus quoted snippet). The audit call checks each value against its snippet, and code rejects cases with no source.
- Textbook limits (such as the SQ curve) should come from code-owned reference implementations, not team-typed numbers.

## 3. Cut for v1, and what is missing

**Cut:**
- All engines but one. Ship own-worlds with numpy/scipy plus one solar engine; chemistry engines come in v2.
- EXTEND. Use USE | NEW only, and add EXTEND once hashing and regression replay work.
- Phenomenon composition.
- Generic metamorphic tests. Keep 2–3 per domain, written into `laws.py`.

**Keep:**
- the registry
- immutability with hashes
- universal ledger checks
- the calibration gate
- the rule that the world is built before the candidate

**Missing:**
- **numpy in the sandbox.** v1 is stdlib-only, so the sandbox and venv change must be designed and approved explicitly.
- **A units library.** For example pint ([unverified] whether it fits the sandbox), or a strict code-owned table.
- **Convergence checks for engine runs.** SCF converged, geometry optimisation converged, mesh independence.
- **Registry hygiene.** Rejected worlds should not appear in the USE menu, and there should be a de-duplication rule so the library doesn't fill with near-copies.
- **License review of engines** for MIT distribution. Engines are only invoked, not vendored, but record each license. [unverified]: exact licenses of solcore and xtb.
- **The world's own README limits must be machine-readable** (ranges in `world.json`), not prose only.

## 4. Verdict

**BUILD WITH CHANGES:**
1. Replace the seed-spread criterion with a model-uncertainty floor (convergence, calibration residual, second world).
2. Accept the world before the candidate exists, in a step blind to the candidate. Every changed knob must be calibrated, and code runs the knob-sensitivity check.
3. Require at least 3 calibration cases across the range, plus held-out cases. Every value needs a fetched source, and textbook limits come from code.
4. Universal laws only as listed in Q2. Bound checks only when the ledger declares their assumptions; no per-band or photon-count checks.
5. Pin each study to world@vN plus a content hash plus a lockfile hash.
6. v1 scope: own-worlds plus one solar engine, USE | NEW only. EXTEND and chemistry engines come in v2.
7. Report results as "in world X vN, calibrated range R", never as an unqualified physical claim.
