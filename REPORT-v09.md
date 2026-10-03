# v09 — main-qi selection

Instruction: adopt the user's fixed branch-main table in the reading repository,
reuse engine hidden-stem ten gods, verify exclusions, and commit locally only.
Date: 2026-10-03. No personal examples, engine/card changes, or push.

## Method and evidence

`prototype/main_qi.py` stores the twelve approved stem IDs in branch-index order.
No list-order inference or new ten-god calculation. It checks unique stem match,
active/production status, target stem and day stem. Unusable branches are excluded
and listed; `complete=false` protects consumers against false absence claims.
Basis is `stems_and_branch_main`; visible day stem excluded, all four branches
included. Unknown-time retry removes both hour stem and branch (seven -> five).
Month main family breaks a tie only when it is among the tied leaders, followed
by the approved family order. Basic reading and its flow are untouched.

Provenance: **통용 본기 표, 원문 출처 미확인** for the full table. Related local
text confirms six pairs, not all twelve; exact catalog/file/section/line and
limits are in `prototype/MAIN-QI-SOURCE.md`. No xuziping code used.

## Synthetic comparison

| Fixture | v08 | v09 | Hour removed in v09 |
|---|---|---|---|
| ordinary | resource (인성) | wealth (재성) | no |
| unknown_classified | output (식상) | resource (인성) | yes |
| ipchun_before | output (식상) | peer (비겁) | no |
| lunar_1940 | peer (비겁) | wealth (재성) | no |

All four fixture sets: zero excluded branches. Twelve current topic outputs
are in `prototype/goldens-v09-topics.json`; historical v08 file is preserved.
Synthetic agreement is implementation evidence, not personality accuracy.

## Verification

`tests-v09-red.log`: expected missing-module failure before implementation.
Seven new tests pass: exact table, seven/five counts, missing/duplicate/invalid
main exclusions, order independence, month tie and input immutability.
`tests-v09-topics.log`: isolated topic run, 19 passed, one integration skip because
the environment was not set for this quick run; not counted as full verification.
Full suite with SAJU_ENGINE_PATH: **148 passed, zero skipped, 116.259 seconds**;
see `tests-v09-all.log`. Four real-engine topic CLI runs and all old base golden
comparisons passed. Engine working tree remained clean.

Commands (pinned Python, bytecode disabled):
`python -B -s -X utf8 -m unittest discover -s prototype -p 'test_*.py' -v`
`python -B -s -X utf8 prototype/check_topic_goldens.py`

Changed: topic selector and its tests; added main-qi module/source note, seven
tests, versioned synthetic goldens, this report and logs. Card pins unchanged.
Identify this local commit with `git log -1 --format=%H -- REPORT-v09.md`.
