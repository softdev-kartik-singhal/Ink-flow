# Engineering decisions

```mermaid
flowchart LR
  JSON --> CLI --> Schema
  Schema --> Parser --> Graph
  Graph --> Reachability --> Definitions
  Definitions --> Validation
  Definitions --> Interpreter
  Inputs --> Interpreter --> Trace
```

1. A recursive descent parser gives each precedence level a function.
Python's full grammar would also accept calls and attributes. The tiny
expression tree supports both name collection and bounded computation.
2. Use adjacency maps and graphlib instead of adding NetworkX for two walks
and an ordering. Edges retain IDs in JSON. Validation checks uniqueness then
compiles routes by source and label. A reverse walk finds nodes trapped away
from End. Topological order puts parents before children for definite assignment.
Walks cost O(V + E). Set propagation costs up to O((V + E) times variable count).
3. Each CLI invocation reads a local file under the caller's filesystem
permissions and returns JSON on stdout. No persistence, image fields, review
flags, API or revision counter yet. Phase 2 needs revision-bound traces before
multi-edit workflows. Snapshots copy the environment so later writes cannot
change earlier steps.

4. Local studio uses a single loopback process and random per-diagram IDs.
Only run on a trusted single-user machine. Images are processed transiently,
with preview pixels retained by the browser. In-memory records keep original
predictions, the latest edited graph, review flag and revision. Every write
compares the revision in one synchronous event-loop section. Delete, expiry or shutdown removes records.
No cloud storage or external inference. Manual charts start with empty predictions.

5. Cut a recognised loop back edge before the parent-first pass.
For an ordinary Decision, intersect the sets of nodes guaranteed on
both continuations in reverse order. Emit to the nearest common
post-dominator, then write that continuation once. Never run downloaded
programs on the server. Isolated tests cover trusted fixtures only.
6. Contours supply candidate boxes. A CNN scores normalized silhouettes.
This keeps training small but misses broken outlines. Two Tesseract readings
per crop preserve grayscale and thresholded evidence. Centerline sampling
from a thick tip candidate tests straight shaft continuity. No crossing
becomes a node merely because lines touch.

```mermaid
flowchart LR
  Browser -->|bounded upload| FastAPI
  FastAPI --> Worker
  Worker --> Rectify --> Contours --> CNN
  CNN --> OCR --> Draft
  Contours --> Arrows --> Draft
  Draft --> Browser
  Browser -->|revision and review| FastAPI
  FastAPI --> Validator
  Validator --> Trace
  Validator --> Python
```
