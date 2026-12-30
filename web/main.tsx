import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ReactFlow,
  Background,
  Controls,
  MarkerType,
  ReactFlowProvider,
  useReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import "./style.css";

type Item = {
  id: string;
  kind: string;
  name?: string;
  expr?: string;
  text?: string;
};
type Link = { id: string; from: string; to: string; branch?: string };
type Chart = { nodes: Item[]; edges: Link[] };
type Point = { x: number; y: number };
type Doc = {
  id: string;
  revision: number;
  graph: Chart;
  positions?: Record<string, Point>;
  reviewed: boolean;
  prediction?: {
    warnings: string[];
    boxes: number[][];
    raw: string[];
    alternatives: unknown[];
  };
};
type Run = {
  visits: string[];
  snapshots: Record<string, number>[];
  output: string[];
  stop: string;
};
const kinds = ["Start", "Read", "Assign", "Decision", "Print", "End"];
const title = (n: Item) =>
  n.kind === "Assign"
    ? n.name + " = " + n.expr
    : n.kind === "Read"
      ? "Read " + n.name
      : n.text !== undefined
        ? "“" + n.text + "”"
        : n.expr || n.kind;
const original: Chart = { nodes: [], edges: [] };
async function request(path: string, body?: unknown, method = "POST") {
  const res = await fetch("/api/" + path, {
    method,
    headers: { "X-Inkflow": "studio" },
    body: body instanceof File ? body : JSON.stringify(body),
  });
  if (!res.ok) throw Error((await res.json()).detail || res.statusText);
  return path === "export" ? res.text() : res.json();
}
function App() {
  const [doc, set] = useState<Doc>(),
    [graph, G] = useState(original),
    [pos, P] = useState<Record<string, Point>>({}),
    [active, A] = useState(""),
    [mode, M] = useState("Parity demo"),
    [photo, F] = useState(""),
    [dirty, D] = useState(true),
    [busy, B] = useState(false),
    [error, E] = useState(""),
    [confirmed, C] = useState(false),
    [inputs, I] = useState('{"n":7}'),
    [run, R] = useState<Run>(),
    [step, S] = useState(0);
  const flow = useReactFlow(),
    upload = useRef<HTMLInputElement>(null);
  const { nodes, edges } = graph,
    node = nodes.find((n) => n.id === active);
  const key = "diagrams/" + doc?.id,
    ref = { id: doc?.id, revision: doc?.revision };
  const ready = doc?.reviewed && !dirty;
  function change(g: Chart) {
    G(g);
    D(true);
    C(false);
    R(undefined);
    E("");
  }
  async function task(fn: () => Promise<void>) {
    B(true);
    E("");
    try {
      await fn();
    } catch (e) {
      E(String(e));
    } finally {
      B(false);
    }
  }
  function open(d: Doc) {
    sessionStorage.setItem("active", d.id);
    set(d);
    G(d.graph);
    P(d.positions || {});
    A(
      d.graph.nodes.find((n) => n.kind === "Decision")?.id ||
        d.graph.nodes[0]?.id ||
        "",
    );
    C(d.reviewed);
    D(false);
    R(undefined);
    setTimeout(() => flow.fitView({ padding: 0.18 }), 100);
  }
  function load(name: string, file?: File) {
    if (doc && dirty && !confirm("Switch diagrams and discard unsaved edits?"))
      return;
    if (file && file.size > 5242880) {
      E("Photo exceeds 5 MiB");
      return;
    }
    task(async () => {
      const d = await request(
        file ? "photo" : "diagrams",
        file || { demo: name },
      );
      if (photo) URL.revokeObjectURL(photo);
      F(file ? URL.createObjectURL(file) : "");
      M(
        file
          ? "Photo review"
          : name === "manual"
            ? "Manual entry"
            : name + " demo",
      );
      open(d);
    });
  }
  useEffect(() => {
    const saved = sessionStorage.getItem("active");
    if (saved)
      task(async () => {
        try {
          open(await request("diagrams/" + saved, undefined, "GET"));
          M("Restored chart");
        } catch {
          sessionStorage.removeItem("active");
          open(await request("diagrams", { demo: "parity" }));
        }
      });
    else load("parity");
  }, []);
  function update(item: Item) {
    change({ ...graph, nodes: nodes.map((n) => (n.id === active ? item : n)) });
  }
  function field(k: "expr" | "text" | "name") {
    return (
      node && (
        <label>
          {k}
          <input
            value={node[k] || ""}
            onChange={(e) => update({ ...node, [k]: e.target.value })}
          />
        </label>
      )
    );
  }
  function route(branch: string) {
    const edge = edges.find(
      (e) => e.from === active && (e.branch || "") === branch,
    );
    return (
      <label key={branch}>
        {branch || "Next"}
        <select
          aria-label={branch || "Next"}
          value={edge?.to || ""}
          onChange={(e) => {
            const rest = edges.filter((t) => t !== edge);
            if (e.target.value)
              rest.push({
                id:
                  edge?.id ||
                  "e" + crypto.randomUUID().replaceAll("-", "").slice(0, 12),
                from: active,
                to: e.target.value,
                ...(branch ? { branch } : {}),
              });
            change({ ...graph, edges: rest });
          }}
        >
          <option value="">Choose destination</option>
          {nodes.map((n) => (
            <option key={n.id} value={n.id}>
              {n.id} · {title(n)}
            </option>
          ))}
        </select>
      </label>
    );
  }
  return (
    <>
      <header>
        <strong>
          <i>↳</i> InkFlow
        </strong>
        <span>Diagram studio</span>
        <button disabled={busy} onClick={() => upload.current?.click()}>
          ↑ Import photo
        </button>
        <input
          hidden
          type="file"
          accept="image/png,image/jpeg"
          ref={upload}
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) load("photo", f);
            e.target.value = "";
          }}
        />
        <button
          className="primary"
          disabled={!ready || busy}
          onClick={() =>
            task(async () => {
              const a = document.createElement("a");
              a.href = URL.createObjectURL(
                new Blob([await request("export", ref)]),
              );
              a.download = "inkflow.py";
              a.click();
              setTimeout(() => URL.revokeObjectURL(a.href), 1000);
            })
          }
        >
          Export .py ↓
        </button>
      </header>
      <div className="bar">
        <b>{mode}</b>
        <small>
          REV {doc?.revision || "–"} · {ready ? "REVIEWED" : "NEEDS REVIEW"}
        </small>
        {["parity", "swapped", "loop", "manual"].map((s) => (
          <button key={s} disabled={busy} onClick={() => load(s)}>
            {s}
          </button>
        ))}
        <button
          disabled={!doc || busy}
          onClick={() =>
            task(async () => {
              await request(key, undefined, "DELETE");
              sessionStorage.removeItem("active");
              set(undefined);
              change(original);
              URL.revokeObjectURL(photo);
              F("");
              M("Choose a chart");
            })
          }
        >
          Delete
        </button>
      </div>
      {busy && <p role="status">Processing locally…</p>}
      {error && (
        <p role="alert">
          {error}{" "}
          <button
            onClick={() =>
              doc
                ? task(async () => open(await request(key, undefined, "GET")))
                : load("parity")
            }
          >
            Reload saved
          </button>
        </p>
      )}
      <main inert={busy} className={photo ? "split" : ""}>
        {photo && (
          <section>
            <h3>Source photo</h3>
            <div className="source">
              <img src={photo} alt="Uploaded flowchart" />
              {doc?.prediction?.boxes.map(([x, y, w, h], j) => (
                <span
                  key={j}
                  style={{
                    left: x * 100 + "%",
                    top: y * 100 + "%",
                    width: w * 100 + "%",
                    height: h * 100 + "%",
                  }}
                >
                  {"N" + j}
                </span>
              ))}
            </div>
            <p>{doc?.prediction?.warnings.join(" ")}</p>
            <details>
              <summary>Raw OCR & candidates</summary>
              <pre>{JSON.stringify(doc?.prediction, null, 2)}</pre>
            </details>
          </section>
        )}
        <article>
          <div className="tools">
            <b>Control flow</b>
            <button
              disabled={!doc}
              onClick={() => {
                const id = "N" + crypto.randomUUID().slice(0, 5);
                change({
                  ...graph,
                  nodes: [...nodes, { kind: "Print", id, text: "" }],
                });
                A(id);
                setTimeout(() => flow.fitView(), 100);
              }}
            >
              ＋ Node
            </button>
          </div>
          {!nodes.length && <p>Add a node or import a photo to begin.</p>}
          <ReactFlow
            fitView
            deleteKeyCode={null}
            nodesConnectable={false}
            onNodeClick={(_, n) => A(n.id)}
            onNodesChange={(changes) => {
              for (const c of changes)
                if (c.type === "position" && c.position) {
                  P((old) => ({ ...old, [c.id]: c.position! }));
                  D(true);
                  R(undefined);
                }
            }}
            nodes={nodes.map((n, j) => ({
              id: n.id,
              position: pos[n.id] || {
                x:
                  !photo && nodes.length === 6 && [3, 4].includes(j)
                    ? j === 3
                      ? -125
                      : 125
                    : 0,
                y: (!photo && nodes.length === 6 && j >= 4 ? j - 1 : j) * 106,
              },
              data: {
                label: (
                  <>
                    <small>
                      {n.id} · {n.kind}
                    </small>
                    {title(n)}
                  </>
                ),
              },
              className:
                n.kind +
                (active === n.id ? " chosen" : "") +
                (run?.visits[step] === n.id ? " visited" : ""),
            }))}
            edges={edges.map((e) => ({
              id: e.id,
              source: e.from,
              target: e.to,
              label: e.branch,
              markerEnd: { type: MarkerType.ArrowClosed },
              style: { stroke: "#506778", strokeWidth: 1.6 },
            }))}
          >
            <Background gap={19} color="#becdc8" />
            <Controls showInteractive={false} />
          </ReactFlow>
        </article>
        <aside>
          <h3>Review diagram</h3>
          <label>
            Selected node
            <select value={active} onChange={(e) => A(e.target.value)}>
              {nodes.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.id} · {title(n)}
                </option>
              ))}
            </select>
          </label>
          {node && (
            <>
              <label>
                Kind
                <select
                  value={node.kind}
                  onChange={(e) => {
                    const kind = e.target.value;
                    change({
                      nodes: nodes.map((n) =>
                        n !== node
                          ? n
                          : {
                              id: active,
                              kind,
                              ...(["Assign", "Read"].includes(kind)
                                ? { name: "n" }
                                : {}),
                              ...(["Assign", "Decision"].includes(kind)
                                ? { expr: "" }
                                : {}),
                              ...(kind === "Print" ? { text: "" } : {}),
                            },
                      ),
                      edges: edges.filter((l) => l.from !== active),
                    });
                  }}
                >
                  {kinds.map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              {node.name !== undefined && field("name")}
              {node.kind === "Print" && (
                <button
                  onClick={() =>
                    update({
                      kind: "Print",
                      id: active,
                      ...(node.text === undefined
                        ? { text: node.expr }
                        : { expr: node.text }),
                    })
                  }
                >
                  Use {node.text === undefined ? "literal" : "expression"}
                </button>
              )}
              {node.expr !== undefined && field("expr")}
              {node.text !== undefined && field("text")}
              {node.kind === "Decision"
                ? ["yes", "no"].map(route)
                : node.kind !== "End" && route("")}
              <button
                onClick={() => {
                  change({
                    nodes: nodes.filter((n) => n !== node),
                    edges: edges.filter(
                      (e) => e.from !== active && e.to !== active,
                    ),
                  });
                  A(nodes.find((n) => n !== node)?.id || "");
                }}
              >
                Remove node
              </button>
            </>
          )}
          <hr />
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => {
                C(e.target.checked);
                D(true);
                R(undefined);
              }}
            />{" "}
            I checked text, operators and arrows
          </label>
          <button
            className="primary"
            disabled={!doc || busy || !nodes.length}
            onClick={() =>
              task(async () => {
                const d = await request(
                  key,
                  { ...ref, graph, positions: pos, reviewed: confirmed },
                  "PATCH",
                );
                set(d);
                D(false);
              })
            }
          >
            Validate & save
          </button>
          <hr />
          <h3>Trace</h3>
          <label>
            Inputs · JSON
            <input
              value={inputs}
              onChange={(e) => {
                I(e.target.value);
                R(undefined);
              }}
            />
          </label>
          <button
            disabled={!ready || busy}
            onClick={() =>
              task(async () => {
                R(
                  await request("trace", {
                    ...ref,
                    inputs: JSON.parse(inputs),
                  }),
                );
                S(0);
              })
            }
          >
            ▶ Run trace
          </button>
          {run && (
            <>
              <p>
                Output · {run.output.join(" / ")} ({run.stop})
              </p>
              <button disabled={!step} onClick={() => S(step - 1)}>
                ←
              </button>{" "}
              {step + 1}/{run.visits.length} · {run.visits[step]}{" "}
              <button
                disabled={step + 1 >= run.visits.length}
                onClick={() => S(step + 1)}
              >
                →
              </button>
              <table>
                <tbody>
                  {Object.entries(run.snapshots[step] || {}).map(([k, v]) => (
                    <tr key={k}>
                      <th>{k}</th>
                      <td>{v}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </aside>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <ReactFlowProvider>
    <App />
  </ReactFlowProvider>,
);
