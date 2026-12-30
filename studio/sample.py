import cv2
import numpy as np


def draw(offset=0):
    im = np.full((760, 640), 255, np.uint8)
    labels = ["Start", "Read n", "Print n", "End"]
    boxes = []
    for i, text in enumerate(labels):
        x, y = 180 + offset, 40 + i * 185
        boxes.append((x, y, 280, 86))
        cv2.rectangle(im, (x, y), (x + 280, y + 86), 0, 3)
        tw = cv2.getTextSize(text, 0, 1.1, 2)[0][0]
        cv2.putText(im, text, (x + 140 - tw // 2, y + 54), 0, 1.1, 0, 2, cv2.LINE_AA)
        if i:
            cv2.line(im, (x + 140, y - 99), (x + 140, y - 10), 0, 2)
            cv2.fillPoly(
                im,
                [np.int32([(x + 130, y - 23), (x + 150, y - 23), (x + 140, y - 3)])],
                0,
            )
    return im, boxes, labels


if __name__ == "__main__":
    cv2.imwrite("fixtures/read.png", draw()[0])
