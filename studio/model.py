"""Contour proposals plus a small CNN over normalized silhouettes."""

import random
import time
import cv2
import torch
from torch import nn
import numpy as np
from pathlib import Path

CLASSES = ["box", "oval", "diamond", "arrowhead"]
WEIGHTS = Path("studio/shapes.pt")
torch.set_num_threads(2)


def model():
    return nn.Sequential(
        nn.Conv2d(1, 8, 3),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(8, 16, 3),
        nn.ReLU(),
        nn.AdaptiveAvgPool2d((4, 4)),
        nn.Flatten(),
        nn.Linear(256, 4),
    )


def silhouette(contour):
    pts = contour.reshape(-1, 2).astype(float)
    pts = (pts - pts.min(0)) / np.maximum(np.ptp(pts, axis=0), 1) * 27 + 2
    return cv2.fillPoly(np.zeros((32, 32), np.float32), [np.int32(pts)], 1)


def classify(contours):
    if not contours:
        return []
    net = model()
    net.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
    with torch.no_grad():
        scores = net(
            torch.tensor(np.stack([silhouette(c) for c in contours]))[:, None]
        ).softmax(1)
    return [(CLASSES[int(row.argmax())], float(row.max())) for row in scores]


def samples(count, seed):
    r = random.Random(seed)
    result = []
    for i in range(count):
        shape = [
            [(0, 0), (80, 0), (80, 80), (0, 80)],
            cv2.ellipse2Poly((40, 40), (40, 40), 0, 0, 360, 20),
            [(0, 40), (40, 0), (80, 40), (40, 80)],
            [(0, 0), (80, 40), (0, 80)],
        ][i % 4]
        angle = r.randrange(360) if i % 4 == 3 else r.uniform(-6, 6)
        pts = cv2.transform(
            np.float32([shape]), cv2.getRotationMatrix2D((40, 40), angle, 1)
        )[0]
        pts += np.array([[r.uniform(-4, 4), r.uniform(-4, 4)] for _ in pts])
        result.append(silhouette(pts))
    return torch.tensor(np.stack(result))[:, None], torch.arange(count) % 4


if __name__ == "__main__":
    start = time.monotonic()
    torch.manual_seed(17)
    net = model()
    opt = torch.optim.Adam(net.parameters(), lr=0.005)
    x, y = samples(1600, 17)
    for epoch in range(8):
        for batch in torch.randperm(len(y)).split(64):
            loss = nn.functional.cross_entropy(net(x[batch]), y[batch])
            opt.zero_grad()
            loss.backward()
            opt.step()
    torch.save(net.state_dict(), WEIGHTS)
    x, y = samples(400, 91)
    print(
        "synthetic silhouette errors",
        int((net(x).argmax(1) != y).sum()),
        "of 400",
        time.monotonic() - start,
    )
