"""Emit structured Python only from checked trees."""

from typing import Any
from .graph import validate
from .language import Expr


def render(expr: Expr) -> str:
    if not expr.children:
        return expr.token if expr.token.isdigit() else f"v[{expr.token!r}]"
    a, b = expr.children
    code = f"({render(a)} {expr.token} {render(b)})"
    return f"bound({code})" if expr.token in {"+", "-", "*", "//", "%"} else code


HEADER = """def bound(x):
    if type(x) is not int or abs(x)>1000000000:
        raise ValueError('integer limit or type')
    return x

def run(inputs):
    v, visits, output = {}, [], []
    def tick(key):
        if len(visits)>=256:
            raise ValueError('step limit')
        visits.append(key)
        return True
"""


def export(data: Any) -> str:
    g = validate(data)
    lines = [HEADER.rstrip()]
    seen = set()

    def emit(key: str, until: str, depth: int) -> None:
        if depth > 16:
            raise ValueError("branch nesting limit")
        pad = "    " * depth
        if key == until:
            lines.append(pad + "pass")
        while key != until:
            if key in seen:
                raise ValueError("unstructured jump")
            seen.add(key)
            node = g.nodes[key]
            route = g.routes[key]
            expr = render(node.expr) if node.expr else repr(node.text)
            tick = f"tick({key!r})"
            if key in g.loops:
                lines.append(pad + f"while {tick} and {expr}:")
                emit(route["yes"], key, depth + 1)
                key = route["no"]
                continue
            lines.append(pad + tick)
            if node.kind == "End":
                lines.append(pad + "return visits, output")
                return
            if node.kind == "Decision":
                join = g.joins[key]
                lines.append(pad + f"if {expr}:")
                emit(route["yes"], join, depth + 1)
                lines.append(pad + "else:")
                emit(route["no"], join, depth + 1)
                key = join
                continue
            if node.kind == "Read":
                lines.append(pad + f"v[{node.name!r}] = bound(inputs[{node.name!r}])")
            if node.kind == "Assign":
                lines.append(pad + f"v[{node.name!r}] = {expr}")
            if node.kind == "Print":
                lines.append(pad + f"output.append(str({expr}))")
            key = route[""]

    emit(g.start, "", 1)
    return (
        "\n".join(lines)
        + "\n\nif __name__ == '__main__':\n    import json, sys\n    print(json.dumps(run(json.loads(sys.argv[1]))))\n"
    )
