"""Private, normalized ground-plane alignment. Never export pixels or descriptors."""
from functools import lru_cache
import cv2
import numpy as np


@lru_cache(maxsize=10)
def features(path, stamp):
    image = cv2.imread(str(path), 0)
    if image is None:
        return None
    h, w = image.shape
    mask = np.zeros_like(image)
    # Skip Earth controls, compass and attribution.
    mask[int(.115*h):int(.927*h), int(.025*w):int(.955*w)] = 255
    keys, desc = cv2.SIFT_create(nfeatures=3200, contrastThreshold=.018).detectAndCompute(image, mask)
    if desc is None or len(keys) < 20:
        return None
    return np.array([k.pt for k in keys]) / [w, h], desc, (w, h)


def match(path, target):
    return align(features(path,path.stat().st_mtime_ns), target)


def align(a, target):
    b = features(target,target.stat().st_mtime_ns)
    if not a or not b:
        return None
    pairs = cv2.BFMatcher().knnMatch(a[1], b[1], k=2)
    good = [i for i, j in pairs if i.distance < .72*j.distance]
    if len(good) < 20:
        return None
    x = a[0][[m.queryIdx for m in good]]
    y = b[0][[m.trainIdx for m in good]]
    H, keep = cv2.findHomography(x, y, cv2.RANSAC, .004, maxIters=3000)
    if H is None or not np.isfinite(H).all() or np.linalg.det(H) <= 0:
        return None
    mask = keep.ravel().astype(bool)
    if mask.sum() < max(20, .45*len(good)):
        return None
    for p in (x[mask], y[mask]):
        if cv2.contourArea(cv2.convexHull(p.astype('float32'))) < .10:
            return None
    pred = cv2.perspectiveTransform(x[None, mask], H)[0]
    err = np.median(np.linalg.norm((pred-y[mask])*b[2], axis=1))
    if err > 3:
        return None
    return dict(matrix=H.tolist(), inliers=int(mask.sum()), median_px=round(float(err), 2))
