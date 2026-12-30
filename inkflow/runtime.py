from typing import Any

from .graph import validate
from .language import bounded, identifier


def trace(data: Any, inputs: dict[str, int], limit: int = 256) -> dict[str, Any]:
    graph = validate(data)
    if type(limit) is not int or not 1 <= limit <= 256:
        raise ValueError("invalid step limit")
    if not isinstance(inputs, dict) or len(inputs) > 256:
        raise ValueError("invalid inputs")
    inputs = {identifier(k): bounded(v) for k, v in inputs.items()}
    env: dict[str, int] = {}
    visits: list[str] = []
    snapshots: list[dict[str, int]] = []
    output: list[str] = []
    key = graph.start
    stop = "step limit"
    for _ in range(limit):
        node = graph.nodes[key]
        branch = ""
        try:
            if node.kind == "Read":
                if node.name not in inputs:
                    raise ValueError("missing input " + node.name)
                env[node.name] = inputs[node.name]
            elif node.expr:
                value = node.expr.compute(env)
                if node.kind == "Decision":
                    branch = "yes" if value else "no"
                elif node.kind == "Assign":
                    env[node.name] = value
                else:
                    output.append(str(value))
            elif node.kind == "Print":
                output.append(node.text)
        except ValueError as error:
            stop = f"{error} at {key}"
            break
        visits.append(key)
        snapshots.append(env.copy())
        if node.kind == "End":
            stop = "end"
            break
        key = graph.routes[key][branch]
    return dict(
        inputs=inputs, visits=visits, snapshots=snapshots, output=output, stop=stop
    )
