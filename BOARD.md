# researcher — board

_Written by `proj` from .proj/board.json; change it with `proj story ...`._

Definition of done: tests pass · docs updated · asked "should this be in the shared library?"

## backlog (2)
- #1 Write down what the project must do (README) (1 pt)
- #2 First working version of `run` (3 pt)

## todo (0)
- (none)

## doing (0)
- (none)

## review (0)
- (none)

## done (0)
- (none)

## Notes from the v1 live study (2026-12-29)
- dtv8 consensus never carries the JSON block (fixed 6-part synthesis); member-medoid fallback works (plan 8/8, sota 4).
- brainstorm mode: members answer in IDEA/SCORE lines, not JSON, so the candidates step needs a brainstorm reader
  (use the ranked ideas in the result's "brainstorm" field) instead of the JSON schema.
- for the paper: log EVERY material/candidate tried with its world result (not only the top one).
- novelty check is weak: v1 joins all key terms into ONE long query (solar study: 0 hits, "no close match"); search each
  term pair / the mechanism phrase separately and require the team to name the closest known work.
- v1 solar study ended AUDIT_FAILED (20:02): baseline was the superseded 34.85 % record (current 35.5 %), candidate
  modeled with zero cost. researcher2: (a) state-of-the-art step must pick the NEWEST certified record (audit found it,
  sota did not); (b) on AUDIT_FAILED, send the audit problems back to the model step for one fix round instead of ending;
  (c) candidate costs (Rs, current loss) must be explicit params, never default 0.
