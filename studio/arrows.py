"""Straight shafts only. A crossing does not introduce a junction."""

import cv2
import numpy as np
from .model import classify


def candidates(mask, boxes):
    ink = mask.copy()
    for x, y, w, h in boxes:
        cv2.rectangle(ink, (x - 5, y - 5), (x + w + 5, y + h + 5), 0, -1)
    thick = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    heads = [
        c
        for c in cv2.findContours(thick, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        if 20 < cv2.contourArea(c) < 1200
    ][:96]
    labels = classify([cv2.convexHull(c) for c in heads])
    dilated = cv2.dilate(ink, np.ones((5, 5), np.uint8))
    results = []
    for c, (label, confidence) in zip(heads, labels):
        center = np.array(cv2.minAreaRect(c)[0])
        ranks = []
        for j, (x, y, w, h) in enumerate(boxes):
            dest = np.clip(center, [x, y], [x + w, y + h])
            delta = dest - center
            distance = np.linalg.norm(delta)
            if distance < 2 or distance > 42:
                continue
            direction = delta / distance
            # Trace straight back from the tip. Reject gaps and turns at crossings.
            for i, (a, b, u, v) in enumerate(boxes):
                if i == j:
                    continue
                source = np.clip(center, [a, b], [a + u, b + v])
                shaft = center - source
                length = np.linalg.norm(shaft)
                if length < 18 or shaft @ direction < 0.91 * length:
                    continue
                pts = np.int32(np.linspace(center, source + shaft / length * 6, 80))
                coverage = float(np.mean(dilated[pts[:, 1], pts[:, 0]] > 0))
                if coverage < 0.75:
                    continue
                score = (
                    coverage
                    * (1 - distance / 100)
                    * (0.8 + 0.2 * confidence if label == "arrowhead" else 0.7)
                )
                ranks.append(
                    {
                        "from": f"N{i}",
                        "to": f"N{j}",
                        "score": round(float(score), 3),
                        "points": [source.tolist(), center.tolist(), dest.tolist()],
                    }
                )
        if ranks:
            results.append(sorted(ranks, key=lambda t: -t["score"])[:3])
    return results


def connect(nodes, rankings):
    edges = []
    for options in rankings:
        best = options[0]
        node = nodes[int(best["from"][1:])]
        prior = [e for e in edges if e["from"] == node["id"]]
        if node["kind"] == "End" or len(prior) >= (
            2 if node["kind"] == "Decision" else 1
        ):
            continue
        edge = {"id": f"e{len(edges)}", "from": node["id"], "to": best["to"]}
        if node["kind"] == "Decision":
            edge["branch"] = "no" if prior else "yes"
        edges.append(edge)
    return edges
