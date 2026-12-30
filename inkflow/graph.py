from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from typing import Any

from .language import Expr, identifier, parse


@dataclass(frozen=True)
class Node:
    kind: str
    name: str = ""
    expr: Expr | None = None
    text: str = ""


@dataclass
class Graph:
    start: str
    nodes: dict[str, Node]
    routes: dict[str, dict[str, str]]
    loops: set[str]
    joins: dict[str, str]


def decode(row: dict[str, Any]) -> Node:
    kind = row.get("kind")
    fields = {
        "Start": set(),
        "End": set(),
        "Read": {"name"},
        "Assign": {"name", "expr"},
        "Decision": {"expr"},
        "Print": {"text"} if "text" in row else {"expr"},
    }
    if (
        not isinstance(kind, str)
        or kind not in fields
        or set(row) != fields[kind] | {"kind", "id"}
    ):
        raise ValueError("invalid node fields")
    text = row.get("text", "")
    if not isinstance(text, str) or len(text) > 256:
        raise ValueError("invalid text")
    text.encode("utf8")
    return Node(
        kind,
        identifier(row["name"]) if "name" in row else "",
        parse(row["expr"], kind == "Decision") if "expr" in row else None,
        text,
    )


def walk(start: str, links: dict[str, set[str]]) -> set[str]:
    seen = set()
    todo = [start]
    while todo:
        key = todo.pop()
        if key not in seen:
            seen.add(key)
            todo.extend(links[key])
    return seen


def validate(data: Any) -> Graph:
    if not isinstance(data, dict) or set(data) != {"nodes", "edges"}:
        raise ValueError("expected nodes and edges")
    ids: set[str] = set()

    def register(row: Any) -> str:
        if not isinstance(row, dict):
            raise ValueError("invalid record")
        key = identifier(row.get("id"))
        if key in ids:
            raise ValueError("duplicate ID " + key)
        ids.add(key)
        return key

    for field, limit in (("nodes", 256), ("edges", 512)):
        if not isinstance(data[field], list) or len(data[field]) > limit:
            raise ValueError("invalid " + field)
    nodes = {register(row): decode(row) for row in data["nodes"]}

    def unique(kind: str) -> str:
        matches = [k for k, n in nodes.items() if n.kind == kind]
        if len(matches) != 1:
            raise ValueError("expected one " + kind)
        return matches[0]

    start, end = unique("Start"), unique("End")
    routes: dict[str, dict[str, str]] = {k: {} for k in nodes}
    parents: dict[str, set[str]] = {k: set() for k in nodes}
    for edge in data["edges"]:
        register(edge)
        if set(edge) - {"id", "from", "to", "branch"}:
            raise ValueError("invalid edge fields")
        src, dst = identifier(edge.get("from")), identifier(edge.get("to"))
        if src not in nodes or dst not in nodes:
            raise ValueError("dangling edge")
        label = edge.get("branch", "")
        if "branch" in edge and label not in ("yes", "no"):
            raise ValueError("invalid branch")
        if label in routes[src]:
            raise ValueError("duplicate branch at " + src)
        routes[src][label] = dst
        parents[dst].add(src)
    for key, node in nodes.items():
        expected = {"Decision": {"yes", "no"}, "End": set()}.get(node.kind, {""})
        if routes[key].keys() != expected:
            raise ValueError("invalid successors at " + key)
    if walk(start, {k: set(v.values()) for k, v in routes.items()}) != nodes.keys():
        raise ValueError("unreachable node")
    if walk(end, parents) != nodes.keys():
        raise ValueError("cannot reach End")
    # Cut only single-entry, straight-line yes bodies returning to their guard.
    loops: set[str] = set()
    forward = {k: set(v.values()) for k, v in routes.items()}
    for guard, route in routes.items():
        if "yes" not in route:
            continue
        prev, cur = guard, route["yes"]
        body: set[str] = set()
        while (
            cur != guard
            and cur not in body
            and nodes[cur].kind in {"Assign", "Print", "Read"}
            and parents[cur] == {prev}
        ):
            body.add(cur)
            prev, cur = cur, routes[cur][""]
        if cur == guard and body:
            loops.add(guard)
            parents[guard].remove(prev)
            forward[prev] = {route["no"]}
    try:
        order = list(TopologicalSorter(parents).static_order())
    except CycleError:
        raise ValueError("unsupported cycle") from None
    post: dict[str, set[str]] = {}
    joins: dict[str, str] = {}
    for k in reversed(order):
        children = {routes[k]["no"]} if k in loops else forward[k]
        common = (
            set.intersection(*(post[c] for c in children))
            if children and all(c in post for c in children)
            else set()
        )
        if "yes" in routes[k] and k not in loops:
            if not common:
                raise ValueError("unsupported jump")
            joins[k] = max(common, key=lambda c: len(post[c]))
        post[k] = common | {k}
    defined: dict[str, set[str]] = {}
    for key in order:
        node = nodes[key]
        known = (
            set.intersection(*(defined[p] for p in parents[key]))
            if parents[key]
            else set()
        )
        if node.expr and (missing := node.expr.names() - known):
            raise ValueError(f"undefined variable {min(missing)} at {key}")
        if node.name:
            known.add(node.name)
        defined[key] = known
    return Graph(start, nodes, routes, loops, joins)
