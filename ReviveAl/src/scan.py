"""Turn a phone picture of a printed photo into a flat photo: find the print, straighten it, reduce glare.

OpenCV only. Images are HxWx3 uint8 RGB; corners are 4x2 float32 in pixels, clockwise from the top left.
"""
import logging
from typing import Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)
WORK_SIDE = 800
MIN_AREA = 0.12              # the print must cover at least this share of the picture
MAX_GLARE = 0.12             # larger bright areas are probably the picture itself (sky, paper border)
MAX_OUT_SIDE = 4000


def order_corners(pts: np.ndarray) -> np.ndarray:
    """Any four points of a convex quad to top-left, top-right, bottom-right, bottom-left."""
    pts = np.asarray(pts, np.float32).reshape(4, 2)
    c = pts.mean(0)
    pts = pts[np.argsort(np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0]))]
    return np.roll(pts, -int(np.argmin(pts.sum(1))), axis=0)


def _leans_on_frame(quad: np.ndarray, shape) -> bool:
    """Two or more corners on the picture's border: a light or dark part of the scene, not a whole print."""
    p, h, w = quad.reshape(4, 2), shape[0], shape[1]
    m = 0.01 * max(h, w)
    on_edge = (p[:, 0] <= m) | (p[:, 0] >= w - 1 - m) | (p[:, 1] <= m) | (p[:, 1] >= h - 1 - m)
    return int(on_edge.sum()) >= 2


def find_print(img: np.ndarray) -> Optional[np.ndarray]:
    """Corners of the largest four-sided shape, or None if there is no convincing one."""
    h, w = img.shape[:2]
    s = min(1.0, WORK_SIDE / max(h, w))
    small = cv2.resize(img, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)
    lab = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_RGB2LAB), (5, 5), 0)
    area = small.shape[0] * small.shape[1]
    kernel = np.ones((5, 5), np.uint8)
    best, best_area = None, MIN_AREA * area
    for ch in cv2.split(lab):
        otsu, binary = cv2.threshold(ch, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        edges = cv2.dilate(cv2.Canny(ch, max(otsu * 0.33, 10), max(otsu * 0.8, 30)), kernel)
        for layer in (edges, binary, 255 - binary):
            layer = cv2.morphologyEx(layer, cv2.MORPH_CLOSE, kernel)
            contours, _ = cv2.findContours(layer, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            for c in contours:
                hull = cv2.convexHull(c)
                a = cv2.contourArea(hull)
                if a <= best_area or a > 0.985 * area:      # the whole frame is not a print on a table
                    continue
                quad = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True)
                if len(quad) == 4 and cv2.contourArea(quad) > 0.9 * a and not _leans_on_frame(quad, small.shape):
                    best, best_area = quad, a
    logger.info("Print detection: %s", "found" if best is not None else "not found")
    return None if best is None else order_corners(best) / s


def _size(q: np.ndarray) -> Tuple[int, int]:
    w = max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3]))
    h = max(np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1]))
    k = min(1.0, MAX_OUT_SIDE / max(w, h, 1))
    return max(1, round(float(w * k))), max(1, round(float(h * k)))


def flatten(img: np.ndarray, corners: np.ndarray, crop: bool = True, straighten: bool = True) -> np.ndarray:
    """crop + straighten: perspective correction. crop only: upright bounding box. straighten only: rotate, keep all."""
    q = order_corners(corners)
    h, w = img.shape[:2]
    if crop and straighten:
        ow, oh = _size(q)
        dst = np.array([[0, 0], [ow - 1, 0], [ow - 1, oh - 1], [0, oh - 1]], np.float32)
        return cv2.warpPerspective(img, cv2.getPerspectiveTransform(q, dst), (ow, oh), flags=cv2.INTER_AREA)
    if crop:
        x0, y0 = np.clip(np.floor(q.min(0)), 0, [w - 1, h - 1]).astype(int)
        x1, y1 = np.clip(np.ceil(q.max(0)), 1, [w, h]).astype(int)
        return np.ascontiguousarray(img[y0:y1, x0:x1])
    if straighten:
        top, bottom = q[1] - q[0], q[2] - q[3]
        angle = float(np.degrees(np.arctan2(*(top + bottom)[::-1])))
        m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        c, s = abs(m[0, 0]), abs(m[0, 1])
        nw, nh = round(h * s + w * c), round(h * c + w * s)
        m[:, 2] += [(nw - w) / 2, (nh - h) / 2]
        return cv2.warpAffine(img, m, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return img


def reduce_glare(img: np.ndarray) -> Tuple[np.ndarray, float]:
    """Fill small blown-out reflections from their surroundings. Returns (image, share of pixels filled).
    What was hidden behind the reflection is lost: the fill is a guess."""
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    v = hsv[..., 2].astype(np.float32)
    side = max(img.shape[:2])
    around = cv2.GaussianBlur(v, (0, 0), max(side / 20, 2))
    mask = ((v > 245) & (hsv[..., 1] < 40) & (v - around > 25)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    k = max(3, side // 150) | 1
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    share = float(mask.mean())
    if share == 0 or share > MAX_GLARE:
        return img, 0.0
    return cv2.inpaint(img, mask * 255, 5, cv2.INPAINT_TELEA), share
