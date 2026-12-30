"""Test candidates in an external simulated world (ai-simworld) called as a command: `<world_cmd> eval <world> -`
with the config as JSON on stdin; the world returns a law-checked result. The world, not the team, owns the physics:
the team only chooses parameters inside the world's schema, and every candidate cost must be a parameter.

Verdict per candidate (code): the world's error on the baseline (|world(baseline) - reported best|) is the
calibration error e; a candidate counts as better IN THE WORLD only if gain > max(2 e, min_gain).
"""
from __future__ import annotations

import json
import subprocess

WORLD_SCHEMA_TEXT = """World "solar.cell" (ai-simworld). Config JSON, ONLY these keys (unknown keys are refused):
- junctions: list of 1 (single junction) or 2 (two-terminal tandem, TOP FIRST, top must have the wider gap) objects:
    eg_ev (0.5-3.5, band gap) OR material ("Si", band gap with its temperature dependence),
    ere (1e-12..1, external radiative efficiency: 1 = radiative limit; real cells 1e-6..0.1),
    absorbed_fraction (0..1, share of above-gap photons absorbed; the rest passes to the cell below),
    deg_dt_ev_per_k (-0.002..0, band-gap temperature coefficient)
- reflectance (0..1, front reflection), parasitic_absorption (0..1, light lost in contacts/TCO),
  r_s_ohm_cm2 (0..100, series resistance), r_sh_ohm_cm2 (1..1e12, shunt resistance)
- conditions: {"mode": "STC"} (default, 25 C, AM1.5G 1000 W/m2) | {"mode": "NOCT"} |
  {"mode": "outdoor", "t_amb_c": .., "wind_m_s": ..}
The world returns efficiency (%), Voc, Jsc, FF and an energy ledger checked against conservation laws. It leaves out:
drift-diffusion/transport barriers (lumped Rs only), photon recycling/luminescent coupling, Urbach tails,
Auger/SRH-specific temperature dependence, degradation."""


def run_world(cmd: list, world: str, cfg: dict, *, run=subprocess.run, timeout: float = 300) -> dict:
    try:
        p = run(cmd + ["eval", world, "-"], input=json.dumps(cfg), capture_output=True, text=True, timeout=timeout)
        r = json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "config_problems": ["world timed out"]}
    except (json.JSONDecodeError, ValueError):
        return {"ok": False, "config_problems": [f"world gave no JSON (exit {getattr(p, 'returncode', '?')}): "
                                                 f"{(getattr(p, 'stderr', '') or '')[-300:]}"]}
    return r


def value(r: dict, metric: str = "efficiency"):
    try:
        return float(r["metrics"][metric]["value"])
    except (KeyError, TypeError, ValueError):
        return None


def problems(r: dict) -> list:
    return list(r.get("config_problems") or []) + [f"law broken: {x}" for x in (r.get("laws") or [])]


def verdicts(base: dict, cands: list, *, reported: float | None, baseline_verified: bool, better: str = "higher",
             min_gain: float = 0.5, calib_max: float = 2.0) -> dict:
    """base/cands: world results (cands: [{"name", "result"}]). Returns the study verdict and one row per candidate."""
    bv = value(base)
    rows = []
    for c in cands:
        v = value(c["result"])
        rows.append({"name": c["name"], "efficiency": v, "problems": problems(c["result"]),
                     "gain": None if v is None or bv is None else (v - bv if better == "higher" else bv - v)})
    out = {"baseline_world": bv, "reported_baseline": reported, "rows": rows}
    if bv is None:
        return {**out, "verdict": "NO_RESULT", "why": "the world refused the baseline: " + "; ".join(problems(base))[:400]}
    if reported is None or not baseline_verified:
        return {**out, "verdict": "UNCALIBRATED", "why": "no verified reported baseline"}
    e = abs(bv - reported)
    out["calibration_error"] = e
    if e > calib_max:
        return {**out, "verdict": "UNCALIBRATED",
                "why": f"world baseline {bv:.2f} is {e:.2f} points from the reported {reported:g} (limit {calib_max})"}
    floor = max(2 * e, min_gain)
    out["gain_floor"] = floor
    for r in rows:
        r["verdict"] = ("REFUSED" if r["efficiency"] is None or r["problems"] else
                        "BETTER_IN_WORLD" if r["gain"] > floor else "NO_EVIDENCE")
    best = [r for r in rows if r["verdict"] == "BETTER_IN_WORLD"]
    if best:
        top = max(best, key=lambda r: r["gain"])
        return {**out, "verdict": "CANDIDATE_BETTER_IN_WORLD",
                "why": f"{top['name']}: +{top['gain']:.2f} points in the world, above the floor {floor:.2f} "
                       f"(2 x calibration error {e:.2f}, min {min_gain})"}
    return {**out, "verdict": "NO_EVIDENCE", "why": f"no candidate beat the baseline by more than {floor:.2f} points"}
