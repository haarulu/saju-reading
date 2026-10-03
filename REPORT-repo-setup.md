# Repository setup report — 2026-10-03

Instruction summary: create a copy-only standalone saju-reading repository, vendor the two approved synthetic fixtures, change copy-local paths only, verify, scan for credentials, and make one local baseline commit without pushing.

## Scope and source preservation

- Copied all 70 source files from the card and prototype folders without moving or deleting originals.
- All 70 copies matched source SHA-256 before edits. Rechecked originals after testing: 0 changes.
- Only two copied Python files changed: `prototype/reading.py` (cards path) and
  `prototype/test_reading.py` (repository-local fixtures path). No assembly/checker behavior changed.
- Copied `MVP-v1.json` and `MVP-historical-v1.json` into `prototype/fixtures/`.
  Both hashes match the engine originals. Paths and SHA-256 are in `prototype/fixtures/SOURCE.md`.
- The engine and source archive were not modified. Engine Git status showed no changes;
  its existing global Git ignore permission warning remained.
- The evidence-loop skill's hash comparison and record-preservation procedure was used.
  Existing failure logs, reports and goldens remain included, not replaced by new successful logs.
- Detailed source inventory: `COPY-VERIFICATION.json`.

## Verification

| Check | Result | Evidence |
|---|---|---|
| Full copied-prototype unittest | 97 passed, 0.680 s | tests-repo-setup.log |
| Isolated interpreter, external temporary working directory | 97 passed, 0.674 s | tests-repo-isolated.log |
| Golden checker | 4/4 passed | goldens-repo-setup.json |
| Ordinary / unknown-time / ipchun / historical lengths | 586 / 311 / 523 / 504 | same artifact |
| Pinned card | version 0.3.2, expected SHA-256 | cards/reading-cards-draft-v0.3.json |
| Source files | 70 unchanged; only two copy-local path edits | COPY-VERIFICATION.json |
| Python path scan | No old engine/workspace/runtime dependency found | scan below |
| Credential scan | No matching provider prefix or configured key values | secret-scan-repo-setup.json |

Card SHA-256: `954b4ab7e2edfd23dcf28c96cd692ba849016e709d8782bcd31126dcd75ffbeb`.

The isolated run used Python's `-I -B` mode and repository-local test data, with the current directory outside this workspace. The existing Python interpreter executable was used, but no engine modules, package installation, network calls or engine calculation were needed. LLM remains disabled. No personal input was run or saved.

## Remaining external path references

All copied Python files were searched, including normally ignored files. No executable path dependency outside the new repository remains. Source fixture data and archived logs are data, not instructions or live runtime imports.

The following 27 non-Python files retain old workspace paths, relative historical setup links or provenance references:
- `prototype/CARD-CONTRACT.md`
- `prototype/engine-v05-start-check.log`
- `prototype/engine-v05-unittest.log`
- `prototype/fixtures/SOURCE.md`
- `prototype/README.md`
- `prototype/REPORT-v02.md`
- `prototype/REPORT-v03.md`
- `prototype/REPORT-v04.md`
- `prototype/REPORT-v05-prerequisite-check.md`
- `prototype/REPORT-v05.md`
- `prototype/REPORT-v06.md`
- `prototype/tests-first.log`
- `prototype/tests-red.log`
- `prototype/tests-v02-red.log`
- `prototype/tests-v02-regression-first.log`
- `prototype/tests-v02-second.log`
- `prototype/tests-v03-red.log`
- `prototype/tests-v03-regression-first.log`
- `prototype/tests-v04-first.log`
- `prototype/tests-v04-red.log`
- `prototype/tests-v04-regression-first.log`
- `prototype/tests-v05-integration-first.log`
- `prototype/tests-v05-policy-red.log`
- `prototype/tests-v05-red.log`
- `prototype/VOICE-GUIDE.md`
- `prototype/tests-v06-integration-first.log`
- `prototype/tests-v06-red.log`

These records were deliberately preserved rather than rewritten as current setup history.
In particular, the copied prototype README/contract still contain historical links or old portable-runtime commands; they are not the new entry point.
Use the new root `README.md` for portable commands. `prototype/fixtures/SOURCE.md` intentionally names the engine originals so future changes can be compared. The original engine paths need not exist to run this repository's tests.

## Credential handling

Both named keys were available in the process environment during the scan. User-scope copies were not present.
Values were read only in memory for exact comparisons (including URL-encoded/decoded forms);
values, hashes of values, or request URLs were not printed, stored, or sent to an API.
The provider-specific key prefix was also scanned. Environment variable names in documentation are not secret values.
This is a targeted leak check, not a guarantee against every possible credential format.

The explicit `.gitignore` contains:
`__pycache__/`, `*.pyc`, `.env`, `*.key`, `*.secret`.
Each pattern was checked with a hypothetical path; no probe files were created.
Logs, golden outputs and reports are not excluded. No matching excluded source file existed.

## Local Git configuration and handoff

- Branch: `main`.
- Exactly this repository path was registered in global `safe.directory`; no wildcard entry was added.
- Local line-ending settings preserve snapshot bytes: `core.autocrlf=false`, `core.safecrlf=true`.
- Repository `.gitattributes` disables automatic text conversion so pinned hashes survive clones
  with different global line-ending settings. Original CRLF logs/fixtures are retained byte-for-byte.
  Git's default whitespace check flags their carriage returns; these are not test failures and
  were not "fixed" by rewriting historical records. The CR-aware whitespace check passed (exit 0).
- Baseline contains 82 files. No source file was excluded by the requested ignore patterns.
- Origin: `https://github.com/haarulu/saju-reading.git`.
- Baseline message: `Initialize standalone saju reading prototype with pinned cards and synthetic fixtures`.
- This report is included in the baseline commit. Read its commit hash with `git log -1 --format=%H`
  (a file cannot contain the hash of the commit that contains itself).
- No fetch, push, remote repository creation, or remote privacy verification was performed.
  Confirm the GitHub repository exists and is private before the user performs the first push.
- The copy is still a draft reading prototype, not production approval or predictive validation.

Open this repository folder in VS Code for subsequent work. The original two folders are retained as requested.
