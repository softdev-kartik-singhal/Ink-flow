import json
import subprocess
import sys
from pathlib import Path
import pytest
from inkflow.runtime import trace
from inkflow.export import export


@pytest.mark.parametrize("name", ["parity", "loop", "swapped"])
def test_trusted(name, tmp_path):
    graph = json.loads(Path("fixtures", name + ".json").read_text())
    script = tmp_path / "checked.py"
    script.write_text(export(graph))
    assert script.read_text().count("tick('E')") == 1
    for n in (0, 7, -4):
        inputs = {"n": n}
        run = trace(graph, inputs)
        assert json.loads(
            subprocess.check_output(
                [sys.executable, "-I", str(script), json.dumps(inputs)], timeout=3
            )
        ) == [run["visits"], run["output"]]


def test_nonterminating():
    graph = json.loads(Path("fixtures/loop.json").read_text())
    graph["nodes"][3]["expr"] = "n"
    assert trace(graph, {"n": 1}, 10)["stop"] == "step limit"
