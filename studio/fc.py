"""Local FC conversion. Never publish source records or writer metadata."""

import json
import sys
import zipfile
from pathlib import Path
from defusedxml.ElementTree import fromstring
import cv2
import numpy as np


def convert(data):
    root = fromstring(data)
    strokes = {
        t.attrib["id"]: np.array(
            [
                list(map(float, p.split()[:2]))
                for p in t.text.strip().strip(",").split(",")
            ]
        )
        for t in root.findall("trace")
    }
    all_points = np.concatenate(list(strokes.values()))
    start = all_points.min(axis=0)
    scale = 1200 / max(1, np.ptp(all_points, axis=0).max())
    image = np.full((1240, 1240), 255, np.uint8)
    for k, p in strokes.items():
        strokes[k] = np.int32((p - start) * scale + 20)
        cv2.polylines(image, [strokes[k]], False, 0, 2)
    symbols = {}
    for group in root.findall("symbols/traceGroup"):
        pts = np.concatenate(
            [strokes[t.attrib["traceDataRef"]] for t in group.findall("traceView")]
        )
        symbols[group.attrib["id"]] = {
            "box": cv2.boundingRect(pts),
            **{a.attrib["type"]: a.text for a in group.findall("annotation")},
        }
    edges = []
    for group in root.findall("relations/symbolGroup"):
        refs = [t.attrib["symbolDataRef"] for t in group.findall("symbolView")]
        if group.findtext("annotation") == "arrow_connection" and len(refs) == 3:
            edges.append({"arrow": refs[0], "from": refs[1], "to": refs[2]})
    return image, dict(symbols=symbols, edges=edges)


def audit(archive):
    writers = set()
    for split in ["Train", "Validation", "Test"]:
        files = archive.read("FC_1.0/FC_" + split + ".txt").decode().split()
        ids = {p.split("_")[0] for p in files}
        if ids & writers:
            raise ValueError("writer leakage")
        writers.update(ids)
        patterns = {p.split("_")[-1][:3] for p in files}
        print(split, len(files), len(ids), sorted(patterns))
        for name in files:
            yield split, name


if __name__ == "__main__":
    with zipfile.ZipFile(".private/fc.zip") as archive:
        for split, name in audit(archive):
            if "--convert" in sys.argv:
                img, labels = convert(archive.read("FC_1.0/" + name))
                path = Path(".private", split, Path(name).name)
                path.parent.mkdir(exist_ok=True)
                cv2.imwrite(str(path.with_suffix(".png")), img)
                path.with_suffix(".json").write_text(json.dumps(labels))
