# Saju reading layer

Independent, deterministic reading prototype using authored draft cards. No LLM or
network call is needed. This is not the saju calculation engine: it consumes an
existing `calculate_mvp` JSON result or calls a separately installed engine through
the v07 command. Interpretations are for self-reflection, not
proof of personality or predictions. Production eligibility remains false.

## Run locally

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
- `--topic temperament relationship work`: append any selected topics in input
  order after the basic reading, with one final disclaimer. The option can repeat;
  duplicates are removed. Omit it for exactly the v07 output. No topics are sent
  to the engine, and no LLM is called.

Topic selection uses explicit visible stem ten gods (year/month/hour, excluding
the day master). The current engine does **not** label principal-qi branch ten gods,
so metadata records `basis=stems_only`; hidden-stem order is never used to invent
that field. Without month principal qi, count ties use peer/output/wealth/power/
resource priority from the approved topic card. For unknown time, disagreeing
candidates are recounted without the hour; continued disagreement omits the topic.
The family is a card-selection count, not a strength or useful-god verdict.

Each topic has its own 100..250-character/no-question check plus the existing
forbidden vocabulary, terminology and ending rules. The base reading keeps its
original separate length budget; combined output may exceed 800 characters.
Rejected/ambiguous topics are omitted without discarding a valid base reading.
Structured selection/count/reason metadata is available from `topics.assemble_topic`;
the CLI prints text only and does not save metadata or personal data.

Only the body and disclaimer go to stdout, or a short non-personal error message.
Exit codes: 0 reading passed, 1 unavailable/abstained/checker failed, 2 input/setup
error. Missing or abstained optional sections remain omitted; checker limits are
unchanged. A short result failing those limits is withheld, not padded.

The CLI disables bytecode, discards engine diagnostics, and installs a process-wide
file-write/network/child-process guard. It does not save inputs or results. Shell
history, process argument inspection, terminal transcripts and explicit output
redirection are outside this application guarantee: do not use logging/transcripts
or redirect a personal run. The engine path must be a trusted local checkout.

Run the full suite with `SAJU_ENGINE_PATH` set (otherwise real-engine tests skip):

```powershell
python -B -s -X utf8 -m unittest discover -s prototype -p "test_*.py" -v
python -B -s -X utf8 prototype/check_goldens.py
python -B -s -X utf8 prototype/compare_goldens.py
```

`prototype/run.py` reads an engine JSON object from standard input and writes the
reading/checks to standard output. Do not persist personal birth inputs or readings
in the repository. The bundled fixtures are synthetic regression inputs only.

## Layout and history

- `cards/`: original draft card versions and source contract/voice guide; v0.3 file
  currently contains version 0.3.3 with a pinned SHA-256.
- `prototype/`: assembler, checker, external-engine CLI and preserved reports/logs.
- `prototype/fixtures/`: two engine-generated synthetic fixtures and `SOURCE.md`.
- `REPORT-repo-setup.md`: setup scope, verification and remaining historical paths.
- `REPORT-v07.md`: engine invocation, approved wording changes and end-to-end checks.
- `REPORT-v08.md`: topic selection, twelve complete synthetic examples and checks.

Start with this README. Copied historical reports and instructions retain their
original workspace paths as evidence, not as current executable setup commands.
Assembler-only tests read repository-local cards and fixtures; v07 integration
tests additionally invoke the external engine named by `SAJU_ENGINE_PATH`.
Failed test logs are preserved intentionally. Golden success is not a claim of
predictive validity. No engine, ephemeris data, Python runtime or credentials are bundled.

The original workspace folders remain untouched. New work should use this copy.
The configured origin is `https://github.com/haarulu/saju-reading.git`; no push is
performed by setup. Confirm the GitHub repository is private before publishing.
