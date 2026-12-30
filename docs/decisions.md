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
compares the revision under a lock. Delete, expiry or shutdown removes records.
No cloud storage or external inference. Manual charts start with empty predictions.
