# Studio API

Use the same origin and X-Inkflow header with value studio for writes.
All examples omit unchanged response fields. The studio waits for the
local worker to finish, so uploads return a draft directly. No job queue.

| Method and route | Input | Result |
|---|---|---|
| POST /api/diagrams | {"demo":"parity"} or {} | {"id":"…","revision":1,"reviewed":false,"graph":{…}} |
| POST /api/photo | raw PNG/JPEG up to 5 MiB, 12 MP | draft plus prediction with raw texts, boxes, inverse transform and ranked alternatives |
| GET /api/diagrams/{id} | none | latest draft or saved record |
| PATCH /api/diagrams/{id} | {"revision":1,"graph":{…},"positions":{},"reviewed":true} | checked record at revision 2 |
| POST /api/trace | {"id":"…","revision":2,"inputs":{"n":7}} | {"visits":["S","A","B","D","E"],"output":["odd"],"stop":"end",…} |
| POST /api/export | {"id":"…","revision":2} | plain Python source |
| DELETE /api/diagrams/{id} | none | {"deleted":true} |

A stale PATCH returns 409 with `{"detail":"Stale revision. Reload saved diagram."}`.
Unreviewed runs return 422 with `{"detail":"Confirm all text and connections first"}`.
Graph validation occurs on full replacement. A rejected edit preserves
the prior record. Invalid images return 422, oversized bodies 413,
busy workers 429 and expired IDs 404. Body timeout is 15 seconds,
recognition timeout 25 seconds, at most two recognition workers, 32
records and 48 shape proposals. The browser displays original pixels.
Overlay coordinates are normalized to the oriented original. The inverse
matrix maps to the resized source. Edits leave raw results intact.

This is a single-user local app. Random IDs act as access capabilities.
Avoid sharing IDs or binding to public interfaces. No account authentication.
The service never executes exported source. The standalone script expects
valid integer inputs and raises exceptions on limits or missing inputs.
Keep private files in .private and remove them when consent expires.
