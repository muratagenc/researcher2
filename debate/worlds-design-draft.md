# researcher2: simulated worlds (design draft for the boss trio)

Owner request (2026-12-29): the researcher must test ideas in an invented simulated world that obeys physics and
chemistry; every invented world is kept for future tests. Chosen option: real open-source science engines where one
exists, our own physics world where none does. New version `researcher2`; researcher v1 stays as the baseline.

## What v1 does now (baseline)
Per study the team writes `model.py` with `evaluate(params, seed) -> float`; baseline and candidate go through it;
a read-only audit call checks it; the harness runs it in a sandbox without network (stdlib only, no numpy); code
decides the verdict (calibration to the cited best value, gain > 2x seed spread). The model is thrown away.

## Proposal: a world library

    worlds/<domain>/<world-name>/v<N>/
        world.json        name, domain, version, kind (engine | own), created_by (run id), parent, status
        world.py          evaluate(config: dict, seed: int) -> {"metrics": {...}, "ledger": {...}}
        laws.py           law checks the world must obey (see below), run by code
        calibration.json  reference cases with known answers + their sources (textbook limits, certified records)
        README.md         what it models, what it leaves out, valid ranges of every parameter

1. **Kept forever, immutable.** A world version is never edited after it is accepted; a change is v<N+1> with
   `parent`. Status: candidate -> accepted (laws + calibration pass) | rejected (kept with the reason).
2. **Choosing a world.** Before the test step the team sees the registry for the domain (names, README summaries,
   valid ranges, calibration results) and answers: USE <world> | EXTEND <world> | NEW. Code checks the candidate's
   parameters are inside the world's valid ranges; outside -> EXTEND or NEW.
3. **Laws, two layers.**
   - Universal laws in researcher code (never written by the team), applied to every evaluate() result through its
     `ledger`: energy out <= energy in (per wavelength/band where given); probabilities/fractions in [0, 1]; no
     negative absolute temperatures, concentrations, densities; efficiency <= Carnot/detailed-balance bound when the
     ledger names the bound's inputs; charge and mass balance when the ledger lists in/out species; finite numbers;
     units declared for every metric (small unit table, SI).
   - Domain laws in `laws.py`, written by the team, reviewed in the audit call, e.g. for photovoltaics:
     PCE <= Shockley-Queisser limit for the band gap; Jsc <= integrated photon flux above the gap; Voc < Eg/q.
   Code also runs metamorphic checks: doubling incident power does not double efficiency; a zero-absorption
   material gives zero current; swapping two identical layers changes nothing.
4. **Calibration before trust.** Every accepted world reproduces its `calibration.json` cases within stated
   tolerances (e.g. SQ limit 33.7% at 1.34 eV under AM1.5G; a certified record cell from the sources). Failing
   worlds are rejected, not used.
5. **Engines.** `kind: engine` worlds wrap an installed open-source simulator through the same evaluate()/ledger
   interface. Engines live in a researcher2 virtual environment (exact package list needs the owner's yes before any
   download). First candidates [unverified which install cleanly]: photovoltaics/optics (pvlib, solcore), atomistic
   chemistry (ASE + a quantum chemistry code such as PySCF or xtb), plus numpy/scipy for own worlds. Engine worlds
   get the same laws + calibration gate.
6. **Run inside the sandbox**, network off, CPU/memory/file limits; the venv is mounted read-only.
7. **Report:** which world (name/version, own or engine), its laws/calibration status, the ledger checks, then the
   code-decided verdict (as v1).

## Open questions
1. Is a world per *domain* the right unit, or per *phenomenon* (optics, transport, thermodynamics) composed?
2. Universal law checks: which are safe to enforce generically without false alarms? Ledger format?
3. How to stop the team from writing a world that is calibrated on the baseline but has a free knob that only the
   candidate turns (the "tautological world")?
4. Engines: which ones are worth installing first for solar cells and chemistry, and how to keep runs inside a
   few CPU-minutes?
5. What should EXTEND be allowed to change, and how do earlier studies stay reproducible (pin world versions)?
6. What to cut for a first version that still answers the owner's request?

---
2026-12-29 18:41 (owner, phone 369): the simulated world is a SEPARATE project. This design and its trio round moved
to ~/swhouse/projects/ai_simworld (name "ai-simworld", phone 376). researcher2 will call it as a command, never import it.
