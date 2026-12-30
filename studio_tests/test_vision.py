import cv2
import numpy as np
from pathlib import Path
from studio.geometry import flatten, proposals
from studio.arrows import candidates
from studio.sample import draw
from studio.vision import analyze, interpret
from inkflow.runtime import trace


def test_touching_contours():
    image, boxes, _ = draw()
    _, found = proposals(image)
    assert len(found) == len(boxes)
    assert interpret(0, "Printn", "box")["expr"] == "n"


def test_photo():
    result = analyze(Path("fixtures/read.png").read_bytes())
    assert len(result["boxes"]) == 4
    assert "missing space" in " ".join(result["warnings"]) or "Print n" in result["raw"]
    assert trace(result["graph"], {"n": -5})["output"] == ["-5"]


def test_crossing():
    mask = np.zeros((400, 400), np.uint8)
    boxes = [(160, 0, 80, 50), (160, 350, 80, 50), (0, 160, 50, 80), (350, 160, 50, 80)]
    for a, b, c in [
        ((200, 50), (200, 343), [(190, 327), (210, 327), (200, 347)]),
        ((50, 200), (343, 200), [(327, 190), (327, 210), (347, 200)]),
    ]:
        cv2.line(mask, a, b, 255, 2)
        cv2.fillPoly(mask, [np.int32(c)], 255)
    links = candidates(mask, boxes)
    assert {(r[0]["from"], r[0]["to"]) for r in links} == {("N0", "N1"), ("N2", "N3")}


def test_perspective():
    im = np.zeros((400, 400), np.uint8)
    pts = np.int32([[30, 30], [375, 50], [355, 370], [40, 355]])
    cv2.fillPoly(im, [pts], 255)
    _, inverse = flatten(im)
    assert np.allclose(
        cv2.perspectiveTransform(np.float32([[[0, 0], [399, 399]]]), inverse)[0],
        pts[[0, 2]],
        atol=2,
    )


def test_metrics():
    from studio.study import edits, iou

    assert edits("Print n", "Printn") == 1
    assert iou((0, 0, 2, 2), (1, 0, 2, 2)) == 1 / 3


def test_rotated_shafts():
    from studio.study import case
    from studio.geometry import deskew

    image, _ = deskew(case("rotation")[0], np.eye(3))
    mask, regions = proposals(image)
    assert len(candidates(mask, [box for box, _ in regions])) == 4


def test_paired_study(tmp_path):
    import json
    from studio.field import evaluate

    (tmp_path / "sample.png").write_bytes(Path("fixtures/read.png").read_bytes())
    case = {
        "image": "sample.png",
        "consent": True,
        "cases": [{"inputs": {"n": 7}, "output": ["odd"]}],
        "reviewed": json.loads(Path("fixtures/parity.json").read_text()),
        "edits": 2,
        "seconds": 10,
    }
    (tmp_path / "manifest.json").write_text(json.dumps([case]))
    data = evaluate(tmp_path)
    assert data["automatic"]["wrong"] == 1 and data["corrected"]["passed"] == 1
