# InkFlow

Import a JPEG or PNG, compare the proposed graph to the photo, fix text
and arrows, step through execution and download reviewed Python. Includes
manual entry and synthetic examples. Recognition is experimental.

## Run the full studio on macOS

Tested on Apple Silicon with Python 3.12 and Node 22.18. From the repository root

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-studio.lock
npm --prefix web ci --cache .private/npm
npm --prefix web run build
python -m uvicorn studio.api:app --host 127.0.0.1 --port 8173 --no-access-log
```

Open http://127.0.0.1:8173. Once installed, processing runs locally. Stop
with Control-C. Use one worker. Restart clears all in-memory records.

**Demo** · Import fixtures/read.png. Compare N0–N3 with the image.
Select a node to edit its kind, text and successors. Drag to move or use
the keyboard node selector and arrow keys on a focused canvas node.
Check the review box, Validate & save, then Run trace. Expect 7. Step
through visits and export inkflow.py. The trusted demo runs with
`python -I inkflow.py '{"n":7}'` and prints visits and output as JSON.
For the swapped demo, set yes to C and no to D. Expect odd for 7.

Use a clear page with closed shapes and separated, straight, filled arrows.
Use Read n, n = n + 1, Print n or Print "even" on one line. Choose manual
entry for unsupported layouts or missing OCR. Inspect both raw readings.
The graph and raw predictions expire after one hour. Browser reload restores
the last saved graph in that tab. Reimport to recover the source preview.
Delete removes the active record. Keep originals separately.

Run `python -m pytest -q` after full setup. With Chrome installed and the
server running use `(cd web && node smoke.mjs)`. For OCR issues check that
npm ci completed and node is on PATH. For stale edits, copy pending changes
before reloading. See [API and privacy](docs/studio.md) and
[release evidence and demo](docs/release.md).

## Lightweight CLI only

From the repository root with Python 3.12 installed, run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pytest -q tests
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
