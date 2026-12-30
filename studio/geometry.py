import cv2
import numpy as np


def flatten(gray):
    h, w = gray.shape
    mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:3]:
        if not 0.45 * h * w < cv2.contourArea(c) < 0.95 * h * w:
            continue
        q = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(q) != 4 or not cv2.isContourConvex(q):
            continue
        pts = q.reshape(4, 2)
        s = pts.sum(1)
        d = np.diff(pts, axis=1).ravel()
        order = [s.argmin(), d.argmin(), s.argmax(), d.argmax()]
        if len(set(order)) != 4:
            continue
        matrix = cv2.getPerspectiveTransform(
            np.float32(pts[order]),
            np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]),
        )
        return cv2.warpPerspective(gray, matrix, (w, h)), np.linalg.inv(matrix)
    return gray, np.eye(3)


def proposals(gray):
    binary = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 35, 9
    )
    contours = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]
    boxes = []
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:500]:
        if cv2.contourArea(c, oriented=True) < 0:
            continue
        x, y, w, h = cv2.boundingRect(c)
        if (
            w < 55
            or h < 32
            or w * h > gray.size * 0.4
            or not 0.42 < cv2.contourArea(c) / (w * h) < 1
        ):
            continue
        if any(
            a <= x + w / 2 <= a + b and t <= y + h / 2 <= t + height
            for (a, t, b, height), _ in boxes
        ):
            continue
        boxes.append(((x, y, w, h), c))
        if len(boxes) >= 48:
            break
    return binary, sorted(boxes, key=lambda item: item[0][1])


def overlay(box, inverse, size):
    x, y, w, h = box
    q = (
        cv2.perspectiveTransform(
            np.float32([[[x, y], [x + w, y], [x + w, y + h], [x, y + h]]]), inverse
        )[0]
        / size
    )
    return [*q.min(0), *np.ptp(q, axis=0)]


def deskew(gray, inverse):
    h, w = gray.shape
    lines = cv2.HoughLinesP(
        cv2.Canny(gray, 60, 150),
        1,
        np.pi / 360,
        65,
        minLineLength=max(65, w // 6),
        maxLineGap=5,
    )
    if lines is None:
        return gray, inverse
    lines = lines.reshape(-1, 1, 4)
    delta = lines[:, 0, 2:] - lines[:, 0, :2]
    angles = np.degrees(np.arctan2(delta[:, 1], delta[:, 0]))
    horizontal = (angles + 90) % 180 - 90
    near = horizontal[np.abs(horizontal) < 14]
    if len(near) < 4:
        return gray, inverse
    angle = float(np.median(near))
    if abs(angle) < 0.6:
        return gray, inverse
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
    return cv2.warpAffine(
        gray, matrix, (w, h), borderValue=255
    ), inverse @ np.linalg.inv(np.vstack([matrix, [0, 0, 1]]))
