import json
import subprocess
import sys
from pathlib import Path

import pytest

from inkflow.graph import validate
from inkflow.runtime import trace


def load(name):
    return json.loads(Path(f"fixtures/{name}.json").read_text())


@pytest.fixture
def graph():
    return load("parity")


@pytest.mark.parametrize("n,path,output", load("expected"))
def test_paths(graph, n, path, output):
    result = trace(graph, {"n": n})
    assert (result["visits"], result["output"], result["stop"]) == (path, output, "end")
    assert result["snapshots"] == [{}] + [{"n": n}] * 4


def test_reversed():
    swapped = load("swapped")
    validate(swapped)
    for n, path, output in load("expected"):
        result = trace(swapped, {"n": n})
        assert result["stop"] == "end"
        assert result["visits"] != path and result["output"] != output


@pytest.mark.parametrize(
    "collection,index,patch,error",
    [
        ("edges", 0, {"to": "Z"}, "dangling"),
        ("edges", 2, {"to": "D"}, "unreachable"),
        ("edges", 2, {"branch": "no"}, "duplicate branch"),
        ("edges", 4, {"to": "C"}, "cannot reach End"),
        ("edges", 4, {"to": "B"}, "cycle"),
        ("nodes", 2, {"expr": "x == 0"}, "undefined"),
        ("nodes", 3, {"id": "D"}, "duplicate ID"),
        ("edges", 0, {"id": "A"}, "duplicate ID"),
        ("nodes", 0, {"kind": "End"}, "one Start"),
        ("nodes", 5, {"kind": "Start"}, "one Start"),
        ("edges", 2, {"branch": "maybe"}, "branch"),
    ],
)
def test_invalid(graph, collection, index, patch, error):
    graph[collection][index].update(patch)
    with pytest.raises(ValueError, match=error):
        validate(graph)


@pytest.mark.parametrize(
    "expr",
    [
        "import os",
        "f()",
        "n.real",
        "1 ** 2",
        "n / 2",
        "1 < 2",
        "1 #",
        "9" * 129,
        "True",
        "1\n",
    ],
)
def test_grammar(graph, expr):
    graph["nodes"][3] = dict(id="C", kind="Print", expr=expr)
    with pytest.raises(ValueError):
        validate(graph)


def test_merge(graph):
    graph["nodes"][3] = dict(id="C", kind="Assign", name="x", expr="n+1")
    graph["nodes"].append(dict(id="P", kind="Print", expr="x"))
    for edge in graph["edges"][-2:]:
        edge["to"] = "P"
    graph["edges"].append({"id": "last", "from": "P", "to": "E"})
    with pytest.raises(ValueError, match="undefined variable x"):
        validate(graph)
    graph["nodes"][4] = dict(id="D", kind="Assign", name="x", expr="-(n*2) // 3 + 1")
    result = trace(graph, {"n": 7})
    assert result["output"] == ["-4"]
    assert "x" not in result["snapshots"][2]


def test_limits(graph):
    assert trace(graph, {}, 1)["stop"] == "step limit"
    assert trace(graph, {})["stop"] == "missing input n at A"
    for value in (True, 1.0, 10**9 + 1):
        with pytest.raises(ValueError):
            trace(graph, {"n": value})
    for expr, error in [
        ("n % 0", "zero divisor"),
        ("1000000000 + 1 - 1", "integer limit"),
    ]:
        graph["nodes"][2]["expr"] = expr + " == 0"
        assert error in trace(graph, {"n": 7})["stop"]


@pytest.mark.parametrize(
    "args,status,key",
    [
        (["validate", "fixtures/parity.json"], 0, "valid"),
        (["trace", "fixtures/parity.json", "--inputs", '{"n":7}'], 0, "output"),
        (["trace", "fixtures/parity.json", "--limit", "1"], 1, "stop"),
        (["trace", "fixtures/parity.json", "--inputs", '{"n":1,"n":2}'], 2, "error"),
    ],
)
def test_cli(args, status, key):
    result = subprocess.run(
        [sys.executable, "-m", "inkflow", *args], capture_output=True, text=True
    )
    assert result.returncode == status
    assert key in json.loads(result.stdout)
