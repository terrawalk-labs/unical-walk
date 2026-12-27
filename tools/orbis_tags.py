"""Recover scale from fixed M00–M07 squares in the registered COLMAP views."""

from collections import defaultdict

import cv2
import numpy as np


def triangulate(rows, focal):
    """Fit the four corners to world rays, dropping inconsistent whole views."""
    if len(rows) < 3:
        return None
    ids, centers, rays = zip(*rows)
    centers, rays = np.array(centers), np.array(rays)
    rays /= np.linalg.norm(rays, axis=2, keepdims=True)
    keep = np.ones(len(rows), dtype=bool)
    for _ in range(4):
        if keep.sum() < max(3, len(rows) * 0.75):
            return None
        lines = rays[keep]
        projector = np.eye(3) - lines[..., None] * lines[..., None, :]
        a = projector.sum(axis=0)
        if np.max(np.linalg.cond(a)) > 500:
            return None  # little translation or only rotation
        b = (projector @ centers[keep, None, :, None]).sum(axis=0)
        corners = np.linalg.solve(a, b)[..., 0]
        delta = corners - centers[keep, None, :]
        depth = (delta * lines).sum(axis=2)
        errors = focal * np.linalg.norm(np.cross(delta, lines), axis=2) / np.maximum(depth, 1e-8)
        bad = ((depth <= 0) | (errors > 2.5)).any(axis=1)
        if not bad.any():
            break
        keep[keep] = ~bad
    else:
        return None
    sides = np.linalg.norm(corners - np.roll(corners, 1, axis=0), axis=1)
    side = np.median(sides)
    diagonals = np.linalg.norm(corners[:2] - corners[2:], axis=1)
    lengths = np.r_[sides, diagonals / np.sqrt(2)]
    if not side > 0 or np.max(abs(lengths / side - 1)) > 0.08:
        return None
    return dict(indices=np.array(ids)[keep].tolist(), side_units=float(side),
                corners_units=corners.tolist(), ray_error_px=float(np.median(errors)))


def measure(images, poses, lens, meta):
    size = float(meta["apriltag_side_m"])
    baseline = meta.get("apriltag_00_01_m")
    if not 0 < size < 10 or (baseline is not None and not size < baseline < 10000):
        raise ValueError("Controlla le unità dei fogli AprilTag")
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    detector = cv2.aruco.ArucoDetector(dictionary, params)
    k = np.array([[lens["fx"], 0, lens["cx"]], [0, lens["fy"], lens["cy"]], [0, 0, 1.]])
    dist = np.array([lens["k"], 0., 0., 0.])
    seen = defaultdict(list)
    for index, center, rotation, *_ in poses:
        gray = cv2.imread(str(images / f"{index:09}.jpg"), cv2.IMREAD_GRAYSCALE)
        corners, ids, _ = detector.detectMarkers(gray)
        if ids is None:
            continue
        for tag, quad in zip(ids.flatten(), corners):
            if tag > 7 or np.sum(ids == tag) != 1 or cv2.contourArea(quad) < 32**2:
                continue
            xy = cv2.undistortPoints(quad, k, dist).reshape(4, 2)
            rays = np.column_stack((xy, np.ones(4))) @ rotation.T
            seen[int(tag)].append((index, center, rays))

    tags = {}
    for tag, rows in seen.items():
        fit = triangulate(rows, lens["fx"])
        if fit:
            tags[f"M{tag:02}"] = fit
    report = dict(detections={f"M{k:02}": len(v) for k, v in seen.items()}, tags=tags)
    if not tags:
        report["warning"] = "AprilTag senza triangolazione valida. Avvicinati e spostati di lato."
        return report
    estimates = [size / fit["side_units"] for fit in tags.values()]
    if baseline is not None:
        if "M00" in tags and "M01" in tags:
            a, b = [np.mean(tags[key]["corners_units"], axis=0) for key in ("M00", "M01")]
            d = np.linalg.norm(a - b)
            if d <= 1e-8:
                raise ValueError("Centri M00 e M01 coincidenti")
            report["pair_scale"] = float(baseline / d)
            estimates.append(report["pair_scale"])
        else:
            report["warning"] = "Coppia M00–M01 incompleta. Scala dai lati visibili."
    if max(estimates) > 1.12 * min(estimates):
        raise ValueError("Scale AprilTag incompatibili. Controlla lato nero, centri e fissaggio dei fogli.")
    report["scale"] = report.get("pair_scale", float(np.median(estimates)))
    return report
