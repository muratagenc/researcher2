"""Calling the debate team: text in, one fenced JSON block out, checked against a schema, one retry.

The team is any command-line debate room that accepts `<folder> --ask @brief --rounds N --consensus --json` and
prints a JSON result with a "consensus" field (dtv-style). Which command: config `team_cmd`, else the environment
variable RESEARCHER_TEAM_CMD, else a local adapter (sharedlib.team.latest(), present only on the author's machine).
The team stays text-only: every call runs in its own empty folder, and the researcher never uses files the team
writes there. Brainstorm mode is used when the team's --help offers it (feature detection), else debate.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import time
from pathlib import Path

NO_TEAM_EXIT = 3


class TeamError(RuntimeError):
    pass


class NoTeam(TeamError):
    """Only local models reachable: the run stops, it never answers with local models alone."""


class Budget:
    """Counts team calls and wall time for the whole run; a step asks before each call."""

    def __init__(self, max_calls: int, hours: float, start: float | None = None):
        self.max_calls, self.seconds = max_calls, hours * 3600
        self.calls, self.start = 0, start if start is not None else time.time()

    def left_s(self) -> float:
        return self.seconds - (time.time() - self.start)

    def check(self) -> None:
        if self.calls >= self.max_calls:
            raise TeamError(f"team call budget used up ({self.max_calls} calls)")
        if self.left_s() <= 60:
            raise TeamError("time budget used up")


def resolve_cmd(cfg: dict) -> list:
    if cfg.get("team_cmd"):
        c = cfg["team_cmd"]
        return list(c) if isinstance(c, list) else shlex.split(c)
    if os.environ.get("RESEARCHER_TEAM_CMD"):
        return shlex.split(os.environ["RESEARCHER_TEAM_CMD"])
    try:                                           # local adapter (not part of the open-source core)
        from sharedlib import team as house_team   # type: ignore
        cmd = house_team.latest()
        if cmd:
            return cmd
    except ImportError:
        pass
    raise TeamError("no team command: set team_cmd in the config or RESEARCHER_TEAM_CMD")


def features(cmd: list, run=subprocess.run) -> dict:
    try:
        h = run(cmd + ["--help"], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        h = ""
    return {"brainstorm": "--brainstorm" in h, "version": " ".join(Path(c).name for c in cmd[-1:])}


FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S)


def _bare_objects(text: str) -> list:
    """Top-level {...} spans that parse as JSON objects (a moderator sometimes drops the fence)."""
    out, depth, start, in_str, esc = [], 0, None, False, False
    for i, ch in enumerate(text):
        if in_str:
            esc = (ch == "\\" and not esc)
            if ch == '"' and not esc:
                in_str = False
            continue
        if ch == '"' and depth:
            in_str = True
        elif ch == "{":
            depth, start = depth + 1, (i if depth == 0 else start)
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0:
                try:
                    if isinstance(json.loads(text[start:i + 1]), dict):
                        out.append(text[start:i + 1])
                except json.JSONDecodeError:
                    pass
    return out


def extract_json(text: str) -> dict:
    """The LAST fenced JSON object in the text (a moderator may quote members' blocks before its own)."""
    blocks = FENCE.findall(text or "") or _bare_objects(text or "")
    if not blocks:
        raise ValueError("no ```json block (and no JSON object) found")
    try:
        v = json.loads(blocks[-1])
    except json.JSONDecodeError as e:
        raise ValueError(f"the json block does not parse: {e}") from None
    if not isinstance(v, dict):
        raise ValueError("the json block is not an object")
    return v


def validate(v, schema, path: str = "$") -> list:
    """Tiny schema check: {"type": ..., "required": [...], "properties": {...}, "items": {...}, "enum": [...],
    "minItems": n}. Returns a list of problems (empty = valid)."""
    t = schema.get("type")
    kinds = {"object": dict, "array": list, "string": str, "boolean": bool}
    if t == "number":
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return [f"{path}: expected a number"]
    elif t in kinds and not isinstance(v, kinds[t]):
        return [f"{path}: expected {t}"]
    errs = []
    if "enum" in schema and v not in schema["enum"]:
        errs.append(f"{path}: must be one of {schema['enum']}")
    if t == "object":
        for k in schema.get("required", []):
            if k not in v:
                errs.append(f"{path}.{k}: missing")
        for k, sub in (schema.get("properties") or {}).items():
            if k in v:
                errs += validate(v[k], sub, f"{path}.{k}")
    if t == "array":
        if len(v) < schema.get("minItems", 0):
            errs.append(f"{path}: needs at least {schema['minItems']} items")
        for i, x in enumerate(v):
            errs += validate(x, schema.get("items") or {}, f"{path}[{i}]")
    return errs


def _leaves(v, path=""):
    if isinstance(v, dict):
        for k, x in v.items():
            yield from _leaves(x, f"{path}.{k}")
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from _leaves(x, f"{path}[{i}]")
    else:
        yield path, v


def _same(a, b) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 0.02 * max(abs(a), abs(b), 1e-9)
    return " ".join(str(a).lower().split()) == " ".join(str(b).lower().split())


def agreement(x: dict, y: dict) -> float:
    """Share of leaf values (by path) that two answers have in common."""
    lx, ly = dict(_leaves(x)), dict(_leaves(y))
    keys = set(lx) | set(ly)
    return sum(1 for k in keys if k in lx and k in ly and _same(lx[k], ly[k])) / max(1, len(keys))


def member_fallback(res: dict, schema: dict) -> tuple[dict, str] | None:
    """When the moderator's consensus has no usable JSON: the members' own valid answers (from the result's
    transcript entries); returns the MEDOID (the answer that agrees most with the others) and its speaker.
    One whole answer is taken, never a mix, so its fields stay consistent with each other. Needs >= 2 answers."""
    valid = []
    for e in res.get("entries") or []:
        if e.get("kind") != "msg" or e.get("human"):
            continue
        try:
            v = extract_json(e.get("text") or "")
        except ValueError:
            continue
        if not validate(v, schema):
            valid.append((e.get("speaker") or "?", v))
    if len(valid) < 2:
        return None
    score = [(sum(agreement(v, w) for j, (_, w) in enumerate(valid) if j != i), i) for i, (_, v) in enumerate(valid)]
    best = max(score)[1]
    return valid[best][1], f"{valid[best][0]} (medoid of {len(valid)} member answers; the consensus had no JSON)"


def call(cmd: list, brief: str, workdir: Path, *, rounds: int = 1, brainstorm: bool = False,
         timeout: float = 5400, run=subprocess.run) -> dict:
    """One team run. Returns the team's JSON result (consensus text in "consensus")."""
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "BRIEF.md").write_text(brief)
    args = cmd + [str(workdir), "--ask", "@" + str(workdir / "BRIEF.md"), "--json"]
    args += ["--brainstorm", "--rounds", str(max(3, rounds))] if brainstorm else ["--rounds", str(rounds), "--consensus"]
    try:
        p = run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise TeamError(f"team call timed out after {timeout:.0f}s") from None
    if p.returncode == NO_TEAM_EXIT or "NO TEAM" in (p.stdout or "")[-2000:]:
        raise NoTeam("the debate team could not form (NO TEAM)")
    try:
        res = json.loads(p.stdout[p.stdout.find("{"):] if "{" in p.stdout else "")
    except json.JSONDecodeError:
        raise TeamError(f"team gave no JSON result (exit {p.returncode}): {(p.stderr or p.stdout)[-400:]}") from None
    (workdir / "result.json").write_text(json.dumps(res, indent=1))
    return res


def brainstorm(cmd: list, brief: str, workdir: Path, budget: Budget, *, rounds: int = 3,
               run=subprocess.run) -> list:
    """Free brainstorm (no JSON asked): returns the team's ranked ideas [{id,title,text,authors,score,rank,...}].
    Every idea is kept, so a report can show everything the team considered."""
    budget.check()
    budget.calls += 1
    res = call(cmd, brief, workdir, rounds=rounds, brainstorm=True,
               timeout=max(300, min(5400, budget.left_s() - 60)), run=run)
    ideas = ((res.get("brainstorm") or {}).get("ideas")) or []
    ideas = [i for i in ideas if isinstance(i, dict) and i.get("title")]
    if not ideas:
        raise TeamError("brainstorm gave no ideas")
    return sorted(ideas, key=lambda i: (i.get("rank") or 10**6))


def ask(cmd: list, brief: str, schema: dict, workdir: Path, budget: Budget, *, rounds: int = 1,
        brainstorm: bool = False, run=subprocess.run, log=print) -> tuple[dict, str]:
    """Ask the team for one JSON block matching `schema`. One retry with the problems listed; then TeamError."""
    fmt = ("ANSWER FORMAT (required; a program reads it): the moderator's final consensus must END with exactly ONE "
           "fenced block ```json ... ``` matching the schema below (no comments inside the JSON). Decide open "
           "questions yourselves and state the assumption in the JSON or the prose; do NOT end with questions for the "
           "lead: nobody will answer them.")
    head = "=== " + fmt + " ===\n\n"
    tail = "\n\n" + fmt + "\nSchema:\n" + json.dumps(schema, indent=1)
    problems: list = []
    for attempt in (1, 2):
        budget.check()
        budget.calls += 1
        extra = ("" if attempt == 1 else "\n\nYOUR LAST ANSWER COULD NOT BE USED: " + "; ".join(problems[:8])
                 + ". Answer again with one valid ```json block.")
        res = call(cmd, head + brief + tail + extra, workdir / f"try{attempt}", rounds=rounds, brainstorm=brainstorm and attempt == 1,
                   timeout=max(300, min(5400, budget.left_s() - 60)), run=run)
        text = res.get("consensus") or ""
        try:
            v = extract_json(text)
            problems = validate(v, schema)
        except ValueError as e:
            problems = [str(e)]
        if not problems:
            return v, text
        fb = member_fallback(res, schema)
        if fb is not None:
            log(f"  consensus not usable ({'; '.join(problems[:2])}); using member answer {fb[1]}")
            return fb[0], text + f"\n\n[researcher: JSON taken from {fb[1]}]"
        log(f"  team answer attempt {attempt} not usable: {'; '.join(problems[:4])}")
    raise TeamError("team answer not usable after a retry: " + "; ".join(problems[:8]))
