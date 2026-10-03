# Saju reading layer

Independent, deterministic reading prototype using authored draft cards. No LLM or
network call is needed. This is not the saju calculation engine: it consumes an
existing `calculate_mvp` JSON result. Interpretations are for self-reflection, not
proof of personality or predictions. Production eligibility remains false.

## Run locally

Use Python 3.10 or later; the prototype uses the standard library only. No API key
is required. From this repository root:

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
  currently contains version 0.3.2 with a pinned SHA-256.
- `prototype/`: assembler, checker, 97 tests and preserved v02-v06 reports/logs.
- `prototype/fixtures/`: two engine-generated synthetic fixtures and `SOURCE.md`.
- `REPORT-repo-setup.md`: setup scope, verification and remaining historical paths.

Start with this README. Copied historical reports and instructions retain their
original workspace paths as evidence, not as current executable setup commands.
The new runtime and tests read only repository-local cards and fixtures.
Failed test logs are preserved intentionally. Golden success is not a claim of
predictive validity. No engine, ephemeris data, Python runtime or credentials are bundled.

The original workspace folders remain untouched. New work should use this copy.
The configured origin is `https://github.com/haarulu/saju-reading.git`; no push is
performed by setup. Confirm the GitHub repository is private before publishing.
