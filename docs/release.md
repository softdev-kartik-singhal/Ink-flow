# Local release report

## Evidence

[FC Database](https://cmp.felk.cvut.cz/~breslmar/flowcharts/) was used locally for
format conversion and split checks only. Place the original FC_database_1.0.zip
at .private/fc.zip and run `python -m studio.fc --convert`. This produces
private PNGs and JSON with symbol boxes and relation references. Train,
validation and test contained 280, 196 and 196 files with disjoint groups
of 10, 7 and 7 writers. The same 17 base pattern IDs occurred in each.
Do not infer layout generalization from the writer split. No FC weights,
writer details or images are shipped. Confirm training rights before using
third-party examples to fit a model.

The shipped CPU CNN was trained with `python -m studio.model` on 1,600
generated silhouettes, seed 17, eight epochs. The generator check used 400
additional silhouettes with seed 91. All 400 classified correctly on this
narrow check. This isolates the classifier from proposal errors.

Run `python -m studio.study` for the automatic stress suite. One increment
chart appears clean, shadowed, blurred and rotated six degrees. Inputs
0, 7 and -4 must print 1, 8 and -3. Counts in boxes and links mean matched,
predicted and reference. Matching uses one-to-one assignment at IoU ≥ 0.5
and directed endpoints with branch labels. Raw grayscale OCR includes
spaces in edit distance. The interpreter can use thresholded OCR when
grayscale is empty.

| Metric | [Initial](study.json) | [Regression](recheck.json) |
|---|---:|---:|
| Charts correct for every input | 3/4 | 4/4 |
| Rejected | 1 | 0 |
| Box precision / recall | 15/20, 15/20 | 20/20, 20/20 |
| Directed edge precision / recall | 12/12, 12/16 | 16/16, 16/16 |
| Exact raw lines | 10/20 | 13/20 |
| Character error rate | 49/120 | 24/120 |

The rerun reused the failing layout. These are regression cases, with
no decision branches, real handwriting or separate arrowhead localization
scores. The crossing and branch swap are independent tests. The scripted
browser correction is separate from the automatic measurements. No human
study has been conducted. Bent connectors, open contours, multiple lines,
weak tips and handwritten comparisons are high-risk inputs. The provisional
yes/no ordering needs visual inspection.

## Private paired evaluation

Reserve new writers and layouts before tuning. Obtain explicit consent for
each image. Store photos and manifest.json in .private/field. Example array

```json
[{"image":"page.png","consent":true,"cases":[{"inputs":{"n":7},"output":["odd"]},{"inputs":{"n":0},"output":["even"]}]}]
```

Run `python -m studio.field` from the project root. Preserve the initial
results privately. Record the reviewed graph from GET /api/diagrams/{id}
under reviewed in each case alongside numeric edits and seconds. Rerun
on the same revision. The command overwrites results.json and prediction
files. Count every rejection in total coverage and report correction time
only for observed sessions. Never commit this directory.

## 45-second pitch

InkFlow helps a student check whether a diagram says what they meant.
I built a local image pipeline and a graph editor that keeps the original
reading visible. A reversed branch can pass every connectivity check,
so the interpreter records which nodes ran and what changed. I test those
paths against expected behavior and compare exported Python on reviewed
examples. One synthetic rotation broke every connection. I kept the failure,
added deskewing and reran the same tests. The next research question is
how well this holds up on new handwriting and how much effort repairs take.

## Two-minute demonstration

- 0–30 s. Import the synthetic read.png. Compare the original line and two OCR crops.
- 30–60 s. Review the graph and step through n = 7. Show the snapshot at Read.
- 60–90 s. Open swapped, review and run. Explain why 7 prints even. Swap yes to C and no to D.
- 90–120 s. Review again, run, show odd, download Python and point out the shared End.

## System design and debugging

Walk through [the architecture](decisions.md) from upload bounds to
worker isolation, revision gating, validation and either tracing or export.
The rotation case originally produced five proposals, zero matched boxes
and zero edges. Axis-aligned normalization distorted the tilted shapes.
The fix estimates a median near-horizontal angle from long lines and
composes the inverse rotation for overlays. The rerun recovered five
matched boxes and four edges. The regression test checks all four shafts.

## Resume bullets

- Built a local React Flow and FastAPI editor with optimistic revision checks, bounded execution and structured Python export, verified by 44 automated tests.
- Implemented contour detection, synthetic PyTorch classification and local OCR, recovering four missing links on a rotated synthetic chart through deskewing.

## Deployment options

Use the README loopback deployment for a single user. A hosted option
would put the built frontend and API behind authenticated HTTPS, with
owner-scoped records, expiring private storage and isolated worker jobs.
Budget for CPU time per upload, memory per concurrent worker, image retention
and traffic. Measure on representative photos before estimating monthly
cost. No hosted service is deployed. Avoid exposing the local API directly.
