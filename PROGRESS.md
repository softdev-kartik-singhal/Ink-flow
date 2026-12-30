# Handoff

## Phase 0 · 68cc29f

docs/language.md, fixtures and environment exclusions define the contract
without dependencies. Parsed all three JSON fixtures locally. For 7 the
remainder is 1, so B should take no to D and print odd. For 0 and -4 expect
C and even. Reproduce with the README setup and the commands below.
Commit subject “Define InkFlow grammar and parity path fixtures”.
[Interview and exercise](docs/interviews/phase-0.md).

## Phase 1 · f465209

inkflow/language.py parses expressions, graph.py checks routes and names,
runtime.py records snapshots and __main__.py handles CLI JSON. tests/test_core.py
covers the public CLI and core. requirements-dev.lock pins pytest, mypy,
Ruff and their dependencies for local and CI use. No runtime packages.
Commit subject “Validate directed graphs and trace bounded InkFlow programs offline”.
[Interview and exercise](docs/interviews/phase-1.md).

```sh
for n in 0 7 -4; do
  python -m inkflow trace fixtures/parity.json --inputs "{\"n\":$n}"
done
python -m inkflow validate fixtures/swapped.json
python -m inkflow trace fixtures/swapped.json --inputs '{"n":7}'
```

Observed on Darwin arm64, Python 3.12.7, default limit 256

| Chart | n | Visits | Output | Stop |
|---|---:|---|---|---|
| parity | 0 | S A B C E | even | end |
| parity | 7 | S A B D E | odd | end |
| parity | -4 | S A B C E | even | end |
| swapped | 7 | S A B C E | even | end |

For 7, A stores n, B computes false, the original no route selects D,
and E stops with n unchanged. Swapped validated successfully but failed
the intended behavior. The regression checks all three mismatches.
Limit 1 stopped after S. Boolean input was rejected.

Local python -m pytest -q recorded 31 passed in 0.20s, zero failed or
skipped. Ruff formatting and lint, strict mypy on five source files and
pip check passed. Hosted CI status unverified. No local blockers.
Cycles are rejected. Validation cannot establish the author's intent.

## Continue

“Read AGENTS.md and PROGRESS.md. Implement phase 2 only. Start with a test
for a stale edit returning 409 and preserving the newer revision. Add the
correction editor, trace table and structured export with reviewed parity
comparisons. Keep the interpreter offline. Push verified milestone commits
to Ink-flow without co-authors, update the handoff and pause.”

## Studio handoff · phases 2–6

The following supersedes the original phase 1 pause. See README for exact
setup, demo, reset and validation commands and docs/release.md for evidence.

| Phase | Revision and delivered change | Observed check |
|---|---|---|
| 2 | 5f5985e · FastAPI, React Flow, typed exporter | Stale revision rejected, exported parity matches interpreter |
| 3 | bf66ad0 · defusedxml, OpenCV and FC conversion | 672 private conversions, pattern overlap |
| 4 | bf66ad0 · PyTorch CNN and Tesseract.js | Printn inferred as Print n, raw retained |
| 5 | 5f5985e and bf66ad0 · loop guard and ranked shafts | Crossing preserved, stationary loop bounded |
| 6 | 7fc3863 and 7980edc · SciPy matching, expiry, deskew and Chrome tests | 3/4 synthetic charts initially, 4/4 on rerun |

Full suite on Darwin arm64 passed 44 tests with no skips. Starlette warns
about the current HTTPX test adapter. Vite ignores an upstream use-client
directive. Core mypy, Ruff, pip check and web build passed locally.
Chrome verified swapped repair, export download, 390px layout and image
to output. Hosted CI status is separate. Interview material continues
in docs/interviews/studio.md.

Continuation prompt for the remaining evidence

“Use the authorised photos and manifest in .private/field. Freeze the
release revision, run the paired field evaluation and report automatic
and reviewed results separately. Keep private inputs off GitHub. Report
missing evidence explicitly.”
