# v07: birth input to an external engine and deterministic reading

Instruction: adopt the approved v0.3.3 card, call the existing engine without
copying/changing it, add birthplace longitude input, verify synthetic goldens,
and create one local commit without pushing. Date: 2026-10-03 (Asia/Seoul).

## Scope and privacy

- Added `prototype/run_reading.py` and dedicated synthetic regression tests.
- Engine location comes only from `SAJU_ENGINE_PATH`; no workspace path is built
  into the CLI or tests. The existing engine's `scripts/mvp_engine.py` is imported
  from that location. Its libraries/data must already be installed locally.
- `--place` accepts a required numeric longitude, not a city name. This selects the
  explicitly allowed longitude alternative, with no invented city coordinates or
  default birthplace. The service remains Korea-only.
- Time accepts HH:MM and HH:MM:SS. Missing time means the existing whole-day
  candidate enumeration. Reference defaults to today in Korea; `none` omits it.
- Lunar `--leap` maps to true; omission remains null/unknown and lets the engine
  resolve ordinary months or abstain for ambiguous ordinary/leap candidates.
- Output is only prose plus the existing disclaimer, or a short generic message.
  Optional abstained sections are omitted by the unchanged selection rules. A
  parent calculation abstention withholds natal prose. No checker relaxation or
  padding: insufficient-length/checker-failing readings remain withheld.
- CLI disables bytecode and blocks filesystem mutations, network access and child
  processes. Engine diagnostics are discarded rather than retained. Exceptions
  never echo birth inputs. Terminal history/transcripts or caller redirection are
  outside application control (see README). Use a trusted engine checkout.
- No personal birth input or generated personal reading was run or saved during
  this implementation. Tests/logs/goldens contain synthetic cases only; earlier
  personal chat results were not copied. No LLM/API calls or uploads.

## Longitude verification (engine read-only)

Within the external engine:

| Location | Verified behavior |
|---|---|
| `scripts/mvp_engine.py:282`, `_points` | Requires/validates longitude, forwards it for known-time and unknown-time paths |
| `src/saju_kr_engine/kernel.py:140,167` | Passes longitude into apparent solar time, then day/hour pillar calculation |
| `src/saju_kr_engine/solar_time.py` | Solar-day coordinate includes `east_longitude_degrees / 360.0` and equation of time |
| `src/saju_kr_engine/mvp_day.py:42,66` | Unknown civil-day candidate enumeration evaluates the kernel with the same input longitude |

Thus `--place` is passed directly as engine `longitude`; the reading wrapper does
not compute or alter solar time, pillars, school scores or luck periods.

## Card changes and golden gate

Verified before editing and after implementation:
`40a750c4f8bbce0f00214c6c72f69f01d5e036f4eeae73f3ac0b680c88a87f01`, version 0.3.3.
The card was supplied modified by the user; this implementation did not edit it.
The diff contains version/review metadata and exactly these two wording changes:

1. Repeated relative-element introduction: `그 기운은 이런 모습으로도 나타나요.`
   becomes `같은 {상대 오행} 기운이 이런 모습으로도 나타나요.`
2. Balanced-element light: `상황에 맞춰 여러 방식을 꺼내 쓰는 힘이 있죠.`
   becomes `어느 자리에 서도 금방 제 몫을 찾아내죠.`

Only the first change appears in the existing four goldens (ordinary: metal).
The second is covered by a synthetic balanced-count mutation test, not personal
data. The assembler hash pin and affected connector were updated. Three nullable
data lookups were also made safe (see regression below); no other selection,
interpretation or checker rules changed. Provenance hashes/validation
metadata change accordingly. Original `goldens-v06.json` is retained untouched;
`goldens-v07.json` holds the v0.3.3 results and is checked against live assembly.

| Synthetic case | v06 chars | v07 chars | Actual engine CLI vs approved expectation |
|---|---:|---:|---|
| ordinary | 586 | 589 | Exact body and disclaimer match; approved connector only |
| unknown_classified | 311 | 311 | Exact match |
| ipchun_before | 523 | 523 | Exact match; original seconds preserved |
| lunar_1940 | 504 | 504 | Exact match; real lunar conversion and historical calculation |

All four pass the unchanged reading checker. Counts are Python `len(body)`,
including spaces/newlines and excluding disclaimer. No unapproved body differences.

## Verification and retained failures

- `tests-v07-before.log`: original hash pin correctly rejected the new source;
  59 attempted tests, 58 errors (class setup failures prevented all 97 from running).
- `tests-v07-cli-red.log`: new tests failed before the CLI existed.
- `tests-v07-first.log`: 21 tests, two failures. The initial *test expectation*
  omitted the approved connector replacement in ordinary. No other golden differed;
  the expectation was corrected explicitly, not generated blindly from the output.
- `tests-v07-all.log`: intermediate full suite, 119 tests passed, zero skipped.
- `tests-v07-final.log`: 121 tests, one real reference-unavailable regression
  failed. The engine correctly returned `current_luck.data = null`, but the old
  assembler called `.get` on it and lost the natal reading. This is a reading-layer
  connection defect, not an engine failure. No golden body was changed to hide it.
- `tests-v07-null-red.log`: targeted synthetic reproduction failed before the
  repair; five environment-dependent integration checks were skipped in this
  deliberately unit-only reproduction. The full configured runs do not skip them.
- Fixed only nullable `calculation.data`, `strength.data`, `current_luck.data`
  accesses in the assembler. This fulfills the requested missing-section behavior;
  status gates and checker thresholds remain unchanged.
- `tests-v07-verified.log`: **121 tests passed, zero skipped, 63.167 seconds**,
  full configured verification after the null repair (97 existing + 24 new tests;
  the four real-engine golden cases are subtests of one integration test).
- Added coverage: missing engine path/environment, required longitude, local-today
  default, seconds, reference omission/failure isolation, lunar 30-day syntax,
  lunar ambiguity preservation/nonexistent leap month, unknown time, out-of-range
  date, malformed input, sanitized engine diagnostics/exceptions, filesystem write
  rejection, per-section/parent abstention, checker failure and pinned golden bytes.
- The engine working tree remained clean. Its full 1,749-test suite was not rerun:
  engine code/data were unchanged; v07 real-engine integration cases were executed.
- Secret/personal-sample scan of changed/new files found no supplied key values,
  Anthropic key prefix, or the earlier personal sample date. Key values were neither
  printed nor saved. This is a targeted check, not a universal privacy guarantee.
- `git diff --check` passed. Current card hash still matches the user's approved
  hash. All four v07 golden checker results pass and no unauthorized body change
  was found. No tests rely on the earlier personal input.

Reproduce from this repository using the engine's Python environment:

```powershell
$env:SAJU_ENGINE_PATH = 'C:\path\to\saju-kr-engine'
python -B -s -X utf8 -m unittest discover -s prototype -p 'test_*.py' -v
python -B -s -X utf8 prototype/check_goldens.py
```

## Changed files and commit scope

Updated: README, user-supplied card, assembler hash/connector/null handling, test_reading and
test_v03/v04/v05/v06 version expectations. Added: run_reading, test_v07,
goldens-v07, this report, and seven synthetic test logs. No engine, vault, original
prototype/material folder or private screenshot archive changes are included.
Historical reports and their old hashes remain historical evidence, not live pins.

One local commit is requested after final checks. No push. The commit containing
this report can be identified with `git log -1 --format=%H -- REPORT-v07.md`.
