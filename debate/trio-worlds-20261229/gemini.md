### 1. Open Questions

1. **Domain vs. phenomenon worlds:** Build **system/device worlds per domain**, not runtime-composed phenomena. Multiphysics couplings (photon recycling, Poisson–drift–diffusion, Joule heating, solvation) are stiff and bidirectional; agent-assembled pipelines break interface conservation and cannot be calibrated separately because experiments measure end-to-end observables. Share reusable math (transfer-matrix optics, constants) as Python library helpers instead.
2. **Universal laws & ledger format:** Enforce only true invariants: `isfinite`, $T \ge 0\text{ K}$, concentrations/densities $\ge 0$, energy fractions $\in [0,1]$ (exclude EQE/quantum yields, which exceed $1$ under singlet fission or carrier multiplication), elemental atom and integer net-charge balance, and **total** energy balance ($E_{\text{out}} + \Delta U_{\text{stored}} \le E_{\text{in}} + \epsilon$). Drop *per-wavelength* energy caps—luminescence, Stokes shift, and upconversion legitimately shift energy across bands. Use a typed schema (`{value, unit, role}` metrics + `energy_balance`, `atom_balance`, `charge_balance` blocks) with mandatory blocks per domain so empty ledgers fail.
3. **Stopping "tautological worlds":** Enforce a **calibration-coverage rule** in code: every parameter differing between `baseline` and `candidate` must take $\ge 2$ distinct values across externally cited `calibration.json` cases (no free knobs dormant during calibration). Blind world creation to the candidate delta, block `world.py` from reading `calibration.json`, and label wins on newly authored `own` worlds `exploratory` until confirmed on an `engine` or hidden holdout set.
4. **First engines & CPU budgets:** For PV, `pvlib` models weather/module systems, not cell materials; pair `tmm` (thin-film optics) or 1D drift-diffusion (`sesame`, wheel status `[unverified]`) with `scipy` (`solcore` covers optics + drift-diffusion, but modern Python builds and LGPL/GPL terms are `[unverified]`). For chemistry, install `ASE` + `xtb`/`tblite` (GFN2-xTB runs 50–150 atoms in <2 CPU-minutes; pip wheels `[unverified]`); cap `PySCF` DFT at $\le 35$ atoms (`[unverified]` on target CPU). Enforce pre-call caps in `world.py` (atom count, basis set, 1D mesh $\le 500$ nodes, SCF cycles), `OMP_NUM_THREADS=1`, and hard `RLIMIT_CPU` timeouts.
5. **EXTEND rules & reproducibility:** `EXTEND` creates immutable `v<N+1>` and must pass a superset of `v<N>`'s `calibration.json` and `laws.py`, matching `v<N>` on overlapping regimes unless demonstrably reducing error on shared empirical benchmarks. Pin studies to `(world, version, world_sha256, venv_lock_sha256)`—immutable `world.py` still drifts if `scipy`, `xtb`, or `PySCF` upgrades underneath it.
6. **First-version cuts:** Cut `EXTEND`, phenomenon composition, core-hardcoded metamorphic rules, and heavy DFT workflows. Ship `USE` and `NEW (v1)` with `numpy/scipy`, one PV optics/device stack, and `ASE + xtb`, gated by mandatory domain ledgers and `calibration.json`.

### 2. Top 3 Ways This Produces Wrong Science (and Fixes)

1. **Deterministic engines breaking `gain > 2x seed spread` (numerical noise crowned as discovery):**
   - *Failure:* Solvers like drift-diffusion, `xtb`, and `PySCF` are effectively deterministic (`seed` spread $\approx 0$). A $0.005\text{ eV}$ shift from finite-mesh aliasing, unconverged SCF, or GFN2-xTB's ~1–5 kcal/mol systematic error `[unverified]` beats `2x seed spread` trivially.
   - *Fix:* Assert solver convergence flags (`converged == True`, force/residual norms) in code, measure numerical error $\sigma_{\text{num}}$ via a $1.5\times$ mesh/SCF-tightness rerun, and require $\text{gain} > 2\sqrt{\sigma_{\text{seed}}^2 + \sigma_{\text{num}}^2 + \sigma_{\text{cal}}^2}$ using the world's calibration RMSE $\sigma_{\text{cal}}$.
2. **Hypothesis-encoded phenomenological knobs:**
   - *Failure:* An `own` world passes SQ/baseline calibration, then adds an ungrounded exponential boost to a candidate-only parameter while respecting upper bounds ($V_{oc} < E_g/q$, PCE $\le$ SQ). Laws and calibration pass; the "discovery" is just an encoded assumption.
   - *Fix:* Require every candidate-varied parameter to span $\ge 2$ empirical `calibration.json` cases, evaluate against hidden holdout cases unreadable by the world author, and run automated 1D sensitivity sweeps ($\partial y/\partial x_i$) for audit inspection.
3. **Vacuous ledgers and physically false "universal" checks:**
   - *Failure:* Conditional triggers (*"when the ledger names inputs"*) let sparse ledgers pass vacuously. Conversely, hardcoded rules like *"doubling incident power does not double efficiency"* reject real physics—e.g., shunt-limited solar cells at low irradiance ($\eta \propto P_{\text{in}}$) or two-photon processes—biasing search away from nonlinear regimes.
   - *Fix:* Make domain ledger blocks mandatory for acceptance, restrict universal code to exact conservation/positivity laws, and move metamorphic tests (power scaling, layer permutation) into domain `laws.py`.

### 3. Cuts for v1 vs. What Is Missing

- **Cut for v1:** `EXTEND` and lineage graphs (`USE` + `NEW v1` suffices); phenomenon composition; core-level metamorphic tests; heavy `PySCF` DFT matrices until semi-empirical budgets are proven.
- **Missing:**
  - **Calibration ground-truth integrity:** Offline agents writing `calibration.json` can hallucinate or cherry-pick reference numbers (`[unverified]` how v1 verifies citations offline). Ship human-curated seed `calibration.json` benchmarks per domain.
  - **Joint applicability-domain checks:** Per-parameter `[min, max]` ranges miss unphysical combinations (steric atomic clashes, invalid charge/spin parity, layers thinner than roughness); require `validate_config(config)` in `laws.py`.
  - **Venv lockfiles & MIT license isolation:** Record `uv.lock`/`conda-lock` hashes in `world.json`, and invoke copyleft engines (GPL/LGPL `[unverified]`) via optional subprocess adapters so `researcher2` stays cleanly MIT.

### 4. Verdict: BUILD WITH CHANGES

1. **Replace `2x seed spread`** with $\text{gain} > 2\sqrt{\sigma_{\text{seed}}^2 + \sigma_{\text{num}}^2 + \sigma_{\text{cal}}^2}$ and fail unconverged solver runs.
2. **Mandate domain ledger schemas** and restrict universal checks to total (not per-band) energy, atom/charge balance, $T \ge 0\text{ K}$, concentrations $\ge 0$, and finiteness; move metamorphic checks to `laws.py`.
3. **Block tautological knobs** by requiring $\ge 2$ empirical calibration points per varied parameter, isolating hidden holdout cases, and marking same-run `NEW` worlds `exploratory`.
4. **Ship human-curated seed `calibration.json` files** and `validate_config(config)` structural checks per domain.
5. **Pin venv lockfile hashes** in `world.json`, enforce pre-solver atom/grid/thread caps, isolate copyleft engines behind subprocesses, and defer `EXTEND` to v2.1.
