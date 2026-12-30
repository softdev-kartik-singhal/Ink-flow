"""Private paired study on authorised local photos and reviewed reference graphs."""

import json
import platform
import subprocess
import time
import statistics
from pathlib import Path
from inkflow.runtime import trace
from .vision import analyze


def outcome(graph, cases):
    try:
        runs = [trace(graph, c["inputs"]) for c in cases]
        return all(
            r["stop"] == "end" and r["output"] == c["output"]
            for c, r in zip(cases, runs)
        )
    except ValueError:
        return None


def evaluate(root):
    start = time.monotonic()
    rows = []
    manifest = json.loads((root / "manifest.json").read_text())
    if not manifest:
        raise ValueError("No cases")
    for i, case in enumerate(manifest):
        if case.get("consent") is not True or not case["cases"]:
            raise ValueError("Missing consent or inputs")
        image = (root / case["image"]).resolve()
        if not image.is_relative_to(root.resolve()) or image.stat().st_size > 5242880:
            raise ValueError("Invalid file")
        prediction = analyze(image.read_bytes())
        (root / f"prediction-{i}.json").write_text(json.dumps(prediction))
        row = dict(
            index=i,
            automatic=outcome(prediction["graph"], case["cases"]),
            cases=case["cases"],
        )
        if "reviewed" in case:
            row.update(
                corrected=outcome(case["reviewed"], case["cases"]),
                edits=case["edits"],
                seconds=case["seconds"],
            )
        rows.append(row)
    report = dict(
        revision=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        machine=platform.system() + " " + platform.machine(),
        elapsed=time.monotonic() - start,
        rows=rows,
    )
    for mode in ["automatic", "corrected"]:
        answers = [r[mode] for r in rows if mode in r]
        report[mode] = dict(
            total=len(answers),
            passed=answers.count(True),
            rejected=answers.count(None),
            wrong=answers.count(False),
        )
    for key in ["seconds", "edits"]:
        values = [r[key] for r in rows if key in r]
        if values:
            report["median_" + key] = statistics.median(values)
    return report


if __name__ == "__main__":
    root = Path(".private/field")
    (root / "results.json").write_text(json.dumps(evaluate(root), indent=2))
