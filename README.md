# InkFlow

Trace a hand-authored algorithm offline. This first milestone checks a directed
graph and records every successful step. The included charts are synthetic.

## Clean start on macOS

From the repository root with Python 3.12 installed, run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pytest -q
```

Only development tools require installation. The CLI uses the standard library.

## Demo

```sh
python -m inkflow trace fixtures/parity.json --inputs '{"n":7}'
```

Expected JSON

```json
{"inputs":{"n":7},"visits":["S","A","B","D","E"],"snapshots":[{},{"n":7},{"n":7},{"n":7},{"n":7}],"output":["odd"],"stop":"end"}
```

## CLI contract

```sh
python -m inkflow validate fixtures/swapped.json
python -m inkflow trace fixtures/swapped.json --inputs '{"n":7}'
python -m inkflow trace fixtures/parity.json --limit 1
python -m inkflow trace fixtures/parity.json --inputs '{"n":true}'
```

Validation returns `{"valid":true}`. The swapped trace takes C and prints even.
Compare visits and output against fixtures/expected.json for the original
chart. Each case stores input n, ordered visits and printed lines.
Success exits 0. A runtime stop exits 1, for example
`{"inputs":{},"visits":["S"],"snapshots":[{}],"output":[],"stop":"step limit"}`.
Invalid graph or input exits 2, for example `{"error":"integer limit or type"}`.
Argument usage errors go to stderr. Omitted inputs default to an empty map.
Each visits index corresponds to the same index in snapshots.

For a disposable copy run `cp fixtures/parity.json /tmp/inkflow-demo-$$.json`
and repeat to reset that copy. The CLI never writes a graph. If Python cannot
find inkflow, return to the repository root. If pytest is missing, activate
.venv and install the lockfile again. Quote JSON in single quotes.

Read the [grammar](docs/language.md), [architecture](docs/decisions.md),
[verification log](PROGRESS.md) and [roadmap](ROADMAP.md).
