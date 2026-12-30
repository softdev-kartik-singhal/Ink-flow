"""Fixed synthetic stress cases. Never used to train the shape classifier."""

import json
import platform
import subprocess
import time
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from inkflow.runtime import trace
from .vision import analyze


def iou(a, b):
    x, y, w, h = a
    u, v, s, t = b
    area = max(0, min(x + w, u + s) - max(x, u)) * max(0, min(y + h, v + t) - max(y, v))
    return area / (w * h + s * t - area) if area else 0


def edits(a, b):
    row = list(range(len(b) + 1))
    for i, c in enumerate(a):
        out = [i + 1]
        for j, d in enumerate(b):
            out.append(min(row[j + 1] + 1, out[-1] + 1, row[j] + (c != d)))
        row = out
    return row[-1]


def case(style):
    labels = ["Start", "Read n", "n = n + 1", "Print n", "End"]
    image = np.full((960, 800), 255, np.uint8)
    boxes = []
    for i, label in enumerate(labels):
        x, y = 225, i * 182 + 36
        boxes.append([x, y, 350, 96])
        if i:
            cv2.line(image, (400, y - 86), (400, y - 12), 0, 2)
            cv2.fillPoly(
                image, [np.int32([(390, y - 24), (410, y - 24), (400, y - 3)])], 0
            )
        cv2.rectangle(image, (x, y), (x + 350, y + 96), 0, 3)
        cv2.putText(
            image,
            label,
            (400 - cv2.getTextSize(label, 0, 1.15, 2)[0][0] // 2, y + 58),
            0,
            1.15,
            0,
            2,
            cv2.LINE_AA,
        )
    if style == "shadow":
        image = np.uint8(image * np.linspace(0.37, 1, 800))
    if style == "blur":
        image = cv2.GaussianBlur(image, (9, 9), 2)
    if style == "rotation":
        mat = cv2.getRotationMatrix2D((400, 480), 6, 1)
        image = cv2.warpAffine(image, mat, (800, 960), borderValue=255)
        boxes = [
            cv2.boundingRect(
                cv2.transform(
                    np.float32([[[x, y], [x + w, y], [x + w, y + h], [x, y + h]]]), mat
                )[0]
            )
            for x, y, w, h in boxes
        ]
    return image, boxes, labels


def evaluate(style):
    image, boxes, labels = case(style)
    data = analyze(cv2.imencode(".png", image)[1].tobytes())
    graph = data["graph"]
    pred = np.array(data["boxes"]).reshape(-1, 4) * [800, 960, 800, 960]
    scores = np.array(
        [
            [iou(a, b) if s[0] == "box" else 0 for b, s in zip(pred, data["shapes"])]
            for a in boxes
        ]
    )
    mapping = {
        f"N{j}": int(i)
        for i, j in zip(*linear_sum_assignment(-scores))
        if scores[i, j] >= 0.5
    }
    links = {
        (mapping.get(e["from"]), mapping.get(e["to"]), e.get("branch"))
        for e in graph["edges"]
    }
    matched = len(links & {(i, i + 1, None) for i in range(4)})
    texts = [""] * 5
    for key, i in mapping.items():
        texts[i] = data["raw"][2 * int(key[1:])]
    checks = []
    for n in (0, 7, -4):
        try:
            result = trace(graph, {"n": n})
            checks.append(result["output"] == [str(n + 1)] and result["stop"] == "end")
        except ValueError:
            checks.append(None)
    return dict(
        style=style,
        boxes=[len(mapping), len(pred), 5],
        links=[matched, len(graph["edges"]), 4],
        raw=data["raw"],
        texts=texts,
        exact=sum(a == b for a, b in zip(labels, texts)),
        characters=sum(map(len, labels)),
        errors=sum(edits(a, b) for a, b in zip(labels, texts)),
        checks=checks,
        passed=all(checks),
    )


if __name__ == "__main__":
    start = time.monotonic()
    rows = [evaluate(s) for s in ["clean", "shadow", "blur", "rotation"]]
    print(
        json.dumps(
            dict(
                revision=subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], text=True
                ).strip(),
                machine=platform.system() + " " + platform.machine(),
                python=platform.python_version(),
                seconds=time.monotonic() - start,
                mode="automatic synthetic increment, IoU >= 0.5",
                inputs=[0, 7, -4],
                samples=len(rows),
                failures=sum(not r["passed"] for r in rows),
                rows=rows,
            ),
            indent=2,
        )
    )
