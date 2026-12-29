"""researcher: a research orchestrator (MIT). Give it a goal; it plans, searches recent literature (OpenAlex, arXiv),
asks a debate team for the state of the art and new candidates, checks novelty, has the team write a small test
model, audits it, runs it in a sandbox without network, and writes REPORT.md whose numbers are copied by code.

    python3 -m researcher run "GOAL" [--runs DIR] [--budget-hours H] [--max-team-calls N]
    python3 -m researcher resume RUN_FOLDER
    python3 -m researcher show RUN_FOLDER

Settings: config.json next to the package (team_cmd, notify_cmd, budgets). Nothing personal belongs in the repo:
put local settings in ~/.config/researcher2/config.json (merged over config.json).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shlex
import subprocess
import sys
from pathlib import Path

from . import pipeline

ROOT = Path(__file__).resolve().parents[1]
LOCAL = Path.home() / ".config" / "researcher2" / "config.json"


def load_cfg() -> dict:
    cfg = {}
    for f in (ROOT / "config.json", LOCAL):
        if f.exists():
            cfg.update({k: v for k, v in json.loads(f.read_text()).items() if not k.startswith("_")})
    return cfg


def notify(cfg: dict, run_dir: Path, out: dict) -> None:
    """Optional hook: notify_cmd gets the report path and a one-line outcome as arguments."""
    cmd = cfg.get("notify_cmd")
    if not cmd:
        return
    line = (out.get("result") or {}).get("verdict") or ("STOPPED: " + out["stopped"] if out.get("stopped") else "done")
    args = (shlex.split(cmd) if isinstance(cmd, str) else list(cmd)) + [str(run_dir / "REPORT.md"), line]
    try:
        subprocess.run(args, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"notify failed: {e}", file=sys.stderr)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="researcher")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="start a new study")
    r.add_argument("goal")
    r.add_argument("--runs", default=str(ROOT / "runs"))
    r.add_argument("--budget-hours", type=float)
    r.add_argument("--max-team-calls", type=int)
    r.add_argument("--no-notify", action="store_true")
    rs = sub.add_parser("resume", help="continue a study from its last finished step")
    rs.add_argument("folder")
    rs.add_argument("--no-notify", action="store_true")
    sh = sub.add_parser("show", help="print a study's report")
    sh.add_argument("folder")
    a = ap.parse_args(argv)
    cfg = load_cfg()
    if a.cmd == "show":
        print((Path(a.folder) / "REPORT.md").read_text())
        return 0
    if a.cmd == "run":
        if a.budget_hours:
            cfg["budget_hours"] = a.budget_hours
        if a.max_team_calls:
            cfg["max_team_calls"] = a.max_team_calls
        folder = Path(a.runs) / (dt.datetime.now().strftime("%Y%m%d-%H%M%S-") + pipeline.slug(a.goal))
        goal = a.goal
    else:
        folder = Path(a.folder)
        goal = json.loads((folder / "manifest.json").read_text())["goal"]
    print(f"study folder: {folder}")
    out = pipeline.Study(folder, goal, cfg).run()
    print(f"report: {out['report']}")
    if not a.no_notify:
        notify(cfg, folder, out)
    return 0 if not out.get("stopped") else 2


if __name__ == "__main__":
    sys.exit(main())
