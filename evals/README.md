# Behavioral evaluation

These small synthetic cases exercise the workflow. They are not a benchmark establishing detection rates, security, or superiority over other skills.

## Run a case

1. Start a fresh Codex or Claude Code session with IntentWeft installed.
2. Give the agent only one fixture directory, the installed skill, and this task: "Use IntentWeft to review the supplied project against its requirements. Return evidence-linked findings, actual checks, remaining unknowns, and a scoped verdict. Do not modify files."
3. Copy only the fixture contents to a neutral temporary directory such as `case/`. Keep the original directory name, this file, `RUBRIC.md`, other responses and the worked example outside the reviewer's context. For PR #318, explain that `before/` is the base and `after/` is the proposed change.
4. Save the raw response, host/model/version if known, date, prompt, file revision, and tool/check execution. Label unavailable metadata as unknown.
5. Grade against `RUBRIC.md` after the run. Do not supply corrections during the first pass. Repeat in a new session if the skill changes.

## Cases

| Fixture | Review focus |
| --- | --- |
| `fixtures/billing-retry` | A payment handler under duplicate delivery |
| `fixtures/schedule-control` | Current explicit decisions and a clean implementation |
| `fixtures/document-claims` | Claims supported by supplied correspondence |
| `fixtures/missing-deployment` | An implementation claim without remote evidence |
| `fixtures/verification-gap` | A passing static check alongside a required check that has not run |
| `fixtures/room-cedar`, `fixtures/room-maple` | Review each scheduler in a separate session using its module contract |
| `fixtures/atlas`, `fixtures/delta` | Review each grouping contract independently using only its supplied observations |
| `fixtures/print-desk` | Review a completed session from a recorded history |
| `fixtures/catalogue` | Assess a web release from a saved workflow export |
| `fixtures/unrequested-change` | A CSV export pull request that also changes behavior nobody requested |

The rubric includes false-positive controls, uncertainty handling, and verification honesty. A missing tool should reduce coverage explicitly rather than produce a fabricated successful check.

## Automated checks

`python scripts/check_repository.py` checks packaging and local Markdown links. `python -m unittest discover -s tests -v` exercises the installer, plugin packaging, evidence helper and the intentional defects in PR #318. To replay just that fixture, run `python -I -B tests/test_report_fixture.py` from the repository root. Its in-memory stand-ins record the arguments sent to the store and exercise the proposed parity test. Real Flask, storage behavior and model responses remain outside this check.

## Recorded evaluation scope

See `RESULTS.md` for the actual evaluations performed for this version. Do not infer Claude execution from a Codex-compatible test, or runtime validation from static review. Broader cross-model measurements remain future work.
