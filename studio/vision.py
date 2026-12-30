import base64
import io
import json
import re
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps
from .geometry import flatten, proposals, overlay, deskew
from .arrows import candidates, connect
from .model import classify


def recognize(crops):
    if not crops or not Path("web/node_modules/tesseract.js").exists():
        return [""] * len(crops)
    lines = b"".join(
        base64.b64encode(cv2.imencode(".png", im)[1]) + b"\n" for im in crops
    )
    try:
        return json.loads(
            subprocess.check_output(["node", "web/ocr.mjs"], input=lines, timeout=14)
        )
    except (subprocess.SubprocessError, OSError, ValueError):
        return [""] * len(crops)


def interpret(index, text, shape):
    key = {"id": f"N{index}"}
    text = text.strip()
    text = re.sub(r"^(print|read)([A-Za-z])$", r"\1 \2", text, flags=re.I)
    low = text.lower()
    if low in ["start", "begin"]:
        return dict(key, kind="Start")
    if low in ["end", "stop"]:
        return dict(key, kind="End")
    if low.startswith(("read ", "input ")):
        return dict(key, kind="Read", name=text.split()[-1])
    if low.startswith(("print ", "output ")):
        value = text.split(maxsplit=1)[1]
        if value[0] in "'\"“":
            return dict(key, kind="Print", text=value.strip("'“”\""))
        return dict(key, kind="Print", expr=value)
    if shape == "diamond" or re.search(r"[<>]|==|!=", text):
        return dict(key, kind="Decision", expr=text)
    if "=" in text:
        name, expr = text.split("=", 1)
        return dict(key, kind="Assign", name=name.strip(), expr=expr.strip())
    return dict(key, kind="Print", text=text)


def analyze(raw):
    with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG"]) as im:
        if im.width * im.height > 12000000 or min(im.size) < 64:
            raise ValueError("Image size")
        gray = ImageOps.exif_transpose(im).convert("L")
        gray.thumbnail((1600, 1600))
        image, inverse = deskew(*flatten(np.asarray(gray)))
    mask, regions = proposals(image)
    boxes = [b for b, _ in regions]
    shapes = classify([c for _, c in regions])
    crops = []
    for (x, y, w, h), (shape, _) in zip(boxes, shapes):
        dx, dy = (w // 5, h // 3) if shape == "diamond" else (w // 10, h // 6)
        for layer in (image, 255 - mask):
            crops.append(layer[y + dy : y + h - dy, x + dx : x + w - dx])
    texts = recognize(crops)
    nodes = [
        interpret(i, texts[2 * i] or texts[2 * i + 1], s[0])
        for i, s in enumerate(shapes)
    ]
    ranks = candidates(mask, boxes)
    warnings = ["Review every arrow, operator and label. Yes/no order is provisional."]
    if any(re.search(r"^(print|read)[A-Za-z]$", t, re.I) for t in texts):
        warnings.append("Inferred a missing space after a keyword. Check the variable.")
    if any(a != b or re.search(r"[=<>!]", a) for a, b in zip(texts[::2], texts[1::2])):
        warnings.append(
            "OCR disagreement or comparison detected. Verify operators against the photo."
        )
    if not any(texts):
        warnings.append("No OCR result. Enter text manually.")
    if not boxes:
        warnings.append("No closed shapes found. Add nodes manually.")
    return dict(
        graph=dict(nodes=nodes, edges=connect(nodes, ranks)),
        warnings=warnings,
        raw=texts,
        shapes=shapes,
        boxes=[overlay(b, inverse, gray.size) for b in boxes],
        inverse=inverse.tolist(),
        alternatives=ranks,
    )


if __name__ == "__main__":
    print(json.dumps(analyze(sys.stdin.buffer.read(5242881))))
