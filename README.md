# Saju reading layer

Independent, deterministic reading prototype using authored draft cards. No LLM or
network call is needed. This is not the saju calculation engine: it consumes an
existing `calculate_mvp` JSON result or calls a separately installed engine through
the v07 command. Interpretations are for self-reflection, not
proof of personality or predictions. Production eligibility remains false.

## Run locally

v15 adds the **리포트** tab to the local UI. It uses the pinned report card's
chapter order, a KASI-published ten-year timeline and the complete engine luck
list. See `REPORT-v15.md` for pre-implementation evidence, holds and a synthetic
full report. `prototype/report.py` exposes `build_report` and a display-only HTTP
projection; the existing CLI and goldens are unchanged. Unlike the older lack/
topic retry, v15 never discards unknown-hour candidates to settle a count choice.
The full suite remains `prototype/run_tests.py` with `SAJU_ENGINE_PATH` required;
any skip fails. The v15 page-script unit test also requires the locally installed
Node.js runtime, without npm packages or network access. The synthetic appendix
can be replayed with `prototype/check_report_example.py`; it takes no user inputs.

The assembler uses Python 3.10+ and the standard library. The v07 command also
requires the external engine's pinned Python environment and local data, including
its ignored ephemeris. No API key is required. From this repository root:

```powershell
$env:SAJU_ENGINE_PATH = 'C:\path\to\saju-kr-engine'
python -B -s -X utf8 prototype/run_reading.py --date 1990-05-17 --time 12:00 --calendar solar --gender male --place 126.978 --reference-date 2000-01-01
```

This is a synthetic test input. Use the Python executable that has the engine's
pinned dependencies; do not install or download data implicitly.

- `--place`: required numeric longitude (east positive), passed unchanged to the
  engine; no city lookup or assumed default. Korea / Asia/Seoul only. A longitude
  does not establish that a birth occurred in Korea; overseas inputs are unsupported.
- `--time`: HH:MM or HH:MM:SS; omitted means the complete unknown-time day, not noon.
- `--gender`: required `male` or `female`, for traditional luck direction only.
- `--calendar`: `solar` (default) or `lunar`; the date uses that calendar.
- `--leap`: marks a lunar leap month. Omitted means unspecified: the engine resolves
  unambiguous months and abstains when ordinary/leap candidates are ambiguous.
- `--reference-date`: today in Korea by default; `none` disables this optional
  calculation for exact historical fixture replay. An unavailable reference must
  not discard the natal reading.
- `--topic temperament love money work lack`: append any selected topics in input
  order after the basic reading, with one final disclaimer. The option can repeat;
  duplicates are removed. Omit it for exactly the v07 output. No topics are sent
  to the engine, and no LLM is called.

Topic counts use year/month/hour stems plus four main-qi branches, reusing the
engine's explicit ten gods. The user-approved reading-only main table and its
limited provenance are documented in prototype/MAIN-QI-SOURCE.md. Metadata records
`basis=stems_and_branch_main`; hidden-stem list order never selects main qi.
Invalid main matches are excluded and recorded. Month main family breaks ties
among the leaders, then peer/output/wealth/power/resource order applies.
Unknown-time dominant-family disagreement retries without both hour stem and
branch. Other life fragments use only common results of original candidates.
Partial counts cannot establish zero-count life claims. Counts are not force,
useful-god selection or predictive evidence.

Temperament has a 100..250-character budget; love/money/work have 100..450.
Each topic has its own no-question check plus the existing
forbidden vocabulary, terminology and ending rules. The base reading keeps its
original separate length budget; combined output may exceed 800 characters.
Rejected/ambiguous topics are omitted without discarding a valid base reading.
Only exact approved life flow fragments permit the duration `10년`; other digits
and numeric scores are rejected. The old relationship/work cards remain as
historical data, not active CLI topics. Health is not a topic.
The `lack` topic uses a separate 150..450-character/no-digit budget. It describes
unweighted count absences, not needed energy or fortune effects. Its family part
requires complete branch-main counts. Unknown-time retry can exclude the hour:
metadata then explicitly distinguishes six-character elements/five-item families
from full-chart counts. Inspect that scope when consuming structured results.
Structured selection/count/reason metadata is available from `topics.assemble_topic`;
the CLI prints text only and does not save metadata or personal data.

`--flow year next_year month` selects solar-term-based flow sections. With `--flow`,
`--topic love money work` selects annual one-fragment additions, not separate life
readings. Month follows its own layout and records all topic selections as ignored.
Without `--flow`, the existing topic behavior is unchanged. Flow metadata (period
start/end, ignored topics, selected relations and omission reasons) is returned by
`flow_source.build_flows`; it is never saved by the CLI. Next year follows the next
Ipchun year, not blindly the civil year plus one. Parent engine abstention and card
checker failures omit that section without padding or relaxing the checker.
See `REPORT-v13.md` for the pinned cards, topology-source limits and withheld cases.

Only the body and disclaimer go to stdout, or a short non-personal error message.
Exit codes: 0 reading passed, 1 unavailable/abstained/checker failed, 2 input/setup
error. Missing or abstained optional sections remain omitted; checker limits are
unchanged. A short result failing those limits is withheld, not padded.

The CLI disables bytecode, discards engine diagnostics, and installs a process-wide
file-write/network/child-process guard. It does not save inputs or results. Shell
history, process argument inspection, terminal transcripts and explicit output
redirection are outside this application guarantee: do not use logging/transcripts
or redirect a personal run. The engine path must be a trusted local checkout.

Run the full suite with `SAJU_ENGINE_PATH` set to the trusted engine checkout.
The runner fails if the path is missing or any test is skipped:

```powershell
python -B -s -X utf8 prototype/run_tests.py
python -B -s -X utf8 prototype/check_goldens.py
python -B -s -X utf8 prototype/compare_goldens.py
```

`prototype/run.py` reads an engine JSON object from standard input and writes the
reading/checks to standard output. Do not persist personal birth inputs or readings
in the repository. The bundled fixtures are synthetic regression inputs only.

## Local review screen (v14)

저장소 폴더에서 실행합니다. 이 이동 작업공간의 기존 Python·엔진을 사용하며 외부에 공개하지 않습니다.
`..\..\portable-runtime\python.exe -B -s -X utf8 prototype/local_web.py`
접속: http://127.0.0.1:8765/ · 종료: Ctrl+C · 입력과 결과를 저장하지 않습니다.

입력 보완: 생년월일은 `YYYYMMDD` 또는 `YYYY-MM-DD`, 시각은 시·분만 입력합니다.
음력은 평달·윤달·모름을 명시적으로 선택합니다. CLI의 `--ordinary-month`는 평달,
`--leap`은 윤달이며, 둘 다 생략하면 기존처럼 모름입니다. 서버를 다시 켠 뒤에는 화면을 새로 열어 주세요.

## Layout and history

- `cards/`: original draft card versions and source contract/voice guide; v0.3 file
  currently contains version 0.3.3 with a pinned SHA-256.
- `prototype/`: assembler, checker, external-engine CLI and preserved reports/logs.
- `prototype/fixtures/`: two engine-generated synthetic fixtures and `SOURCE.md`.
- `REPORT-repo-setup.md`: setup scope, verification and remaining historical paths.
- `REPORT-v07.md`: engine invocation, approved wording changes and end-to-end checks.
- `REPORT-v08.md`: topic selection, twelve complete synthetic examples and checks.
- `REPORT-v09.md`: approved main table and family-selection changes.
- `REPORT-v10.md`: life-topic rules, twelve complete examples and checks.
- `REPORT-v11.md`: absence rules, four complete examples and checks.
- `REPORT-v12.md`: approved life-card variants, contextual money openers and repetition comparison.

Start with this README. Copied historical reports and instructions retain their
original workspace paths as evidence, not as current executable setup commands.
Assembler-only tests read repository-local cards and fixtures; v07 integration
tests additionally invoke the external engine named by `SAJU_ENGINE_PATH`.
Failed test logs are preserved intentionally. Golden success is not a claim of
predictive validity. No engine, ephemeris data, Python runtime or credentials are bundled.

The original workspace folders remain untouched. New work should use this copy.
The configured origin is `https://github.com/haarulu/saju-reading.git`; no push is
performed by setup. Confirm the GitHub repository is private before publishing.
