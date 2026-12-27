"""Align a connected SfM model to gravity, metric motion and campus ENU."""

import copy
import csv
import gzip
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import interp1d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation, Slerp

GROUND = (
    Path(__file__).resolve().parents[1] / "data/ground_truth/lidar_dtm_grid.json.gz"
)


def samples(folder, name, columns, start):
    path = folder / (name + ".csv")
    if not path.is_file() or path.is_symlink():
        return np.empty((0, len(columns) + 1))
    rows = []
    with path.open() as f:
        for r in csv.DictReader(f):
            try:
                row = [
                    (int(r["timestamp_ns"]) - start) * 1e-9,
                    *[float(r[k]) for k in columns],
                ]
            except (KeyError, ValueError, TypeError):
                continue
            if np.isfinite(row).all() and (not rows or row[0] > rows[-1][0]):
                rows.append(row)
    return np.asarray(rows).reshape(-1, len(columns) + 1)


def sensors(folder, meta):
    start = meta["video_start_elapsed_ns"]
    data = {"sensor_orientation": meta.get("sensor_orientation_deg", 90)}
    markers = folder / "markers.json"
    data["baselines"] = []
    if markers.is_file() and not markers.is_symlink():
        notes = json.loads(markers.read_text())
        for first, last in itertools.pairwise(notes):
            if "camera_distance_from_previous_m" in last:
                data["baselines"].append(
                    (
                        (first["timestamp_ns"] - start) * 1e-9,
                        (last["timestamp_ns"] - start) * 1e-9,
                        float(last["camera_distance_from_previous_m"]),
                    )
                )
    for key, fields in {
        "rotation": "qx qy qz qw",
        "game_rotation": "qx qy qz qw",
        "mag": "mx_ut my_ut mz_ut",
        "pressure": "pressure_hpa",
        "gps": "lat lon accuracy_m",
    }.items():
        data[key] = samples(folder, key, fields.split(), start)
    for name, fields in (
        ("gyro", "gx_rads gy_rads gz_rads"),
        ("accel", "ax_ms2 ay_ms2 az_ms2"),
    ):
        raw = samples(folder, name + "_raw", fields.split() + ["bx", "by", "bz"], start)
        normal = samples(folder, name, fields.split(), start)
        if len(raw) > max(2, len(normal)) and (
            not len(normal)
            or (raw[0, 0] < normal[0, 0] + 0.1 and raw[-1, 0] > normal[-1, 0] - 0.1)
        ):
            data[name] = np.column_stack((raw[:, 0], raw[:, 1:4] - raw[:, 4:]))
            data[name + "_source"] = "raw-bias"
        else:
            data[name] = normal
            data[name + "_source"] = "calibrated"
    return data


def synchronize(t, cameras, gyro):
    # Compare interval rotation magnitudes without assuming camera/IMU axes.
    if len(gyro) < 20 or len(t) < 10:
        return 0.0
    dt = np.diff(t)
    omega = (cameras[:-1].inv() * cameras[1:]).magnitude() / dt
    if np.std(omega) < 0.04:
        return 0.0
    speed = np.linalg.norm(gyro[:, 1:], axis=1)
    angle = cumulative_trapezoid(speed, gyro[:, 0], initial=0)

    def loss(offset):
        predicted = np.diff(np.interp(t + offset, gyro[:, 0], angle)) / dt
        return float(np.mean(np.minimum(abs(omega - predicted), 0.35)))

    best = min(np.arange(-0.25, 0.251, 0.005), key=loss)
    return float(best) if abs(best) < 0.249 and loss(best) < 0.85 * loss(0) else 0.0


def orientation(data, t, cameras, rotation, diagnostics):
    # Standard rear landscape sensor, corrected for MP4 display rotation.
    device = Rotation.from_euler(
        "z", rotation - data.get("sensor_orientation", 90), degrees=True
    ) * Rotation.from_euler("x", 180, degrees=True)
    mag = data["mag"]
    disturbed = False
    if len(mag):
        strength = np.linalg.norm(mag[:, 1:], axis=1)
        disturbed = float(np.mean((strength < 20) | (strength > 75))) > 0.25
        diagnostics.update(
            magnetic_field_uT=float(np.median(strength)), magnetic_disturbance=disturbed
        )
    for source in ("game_rotation", "rotation"):
        if source == "rotation" and disturbed:
            continue
        q = data[source]
        q = q[np.abs(np.linalg.norm(q[:, 1:], axis=1) - 1) < 0.02]
        if len(q) < 8:
            continue
        attitude = Slerp(q[:, 0], Rotation.from_quat(q[:, 1:]))
        valid = (t >= q[0, 0]) & (t <= q[-1, 0])
        if valid.sum() < 6:
            continue
        estimates = attitude(t[valid]) * device * cameras[valid].inv()
        mean = estimates.mean()
        errors = (estimates * mean.inv()).magnitude()
        good = errors < np.radians(10)
        if good.mean() < 0.75:
            continue
        diagnostics.update(
            attitude=source, attitude_error_deg=float(np.degrees(np.median(errors)))
        )
        return estimates[good].mean(), attitude, q
    raise ValueError("Orientamento IMU assente o incoerente con le rotazioni visive")


def inertial_scale(t, points, accel, attitude, q):
    # Equal-duration second differences cancel unknown initial velocity.
    # Demeaning also removes constant residual gravity and accelerometer bias.
    if len(accel) < 100 or t[-1] - t[0] < 8 or max(np.diff(t)) > 1.1:
        return None
    acc = accel[
        (accel[:, 0] >= max(q[0, 0], t[0])) & (accel[:, 0] <= min(q[-1, 0], t[-1]))
    ]
    if len(acc) < 100 or max(np.diff(acc[:, 0])) > 0.06 or max(np.diff(q[:, 0])) > 0.12:
        return None
    a = attitude(acc[:, 0]).apply(acc[:, 1:])
    a -= np.mean(a, axis=0)
    vel = cumulative_trapezoid(a, acc[:, 0], axis=0, initial=0)
    pos = cumulative_trapezoid(vel, acc[:, 0], axis=0, initial=0)
    estimates = []
    for h in (0.8, 1.3):
        grid = np.arange(acc[0, 0] + h, acc[-1, 0] - h, 0.25)
        if len(grid) < 18:
            return None

        def second(x, y, grid=grid, h=h):
            f = interp1d(x, y, axis=0, bounds_error=False, fill_value=(y[0], y[-1]))
            d = f(grid - h) - 2 * f(grid) + f(grid + h)
            return d - d.mean(axis=0)

        x, y = second(t, points), second(acc[:, 0], pos)
        if np.mean(y * y) ** 0.5 < 0.045 or np.sum(x * x) < 1e-8:
            return None
        s = np.sum(x * y) / np.sum(x * x)
        if s <= 0 or np.linalg.norm(s * x - y) > 0.4 * np.linalg.norm(y):
            return None
        estimates.append(s)
    if max(estimates) > 1.18 * min(estimates):
        return None
    return float(np.mean(estimates))


def gps_fit(t, points, gps, origin, fixed_scale=None):
    # Align in the horizontal plane only. Android GNSS altitude isn't DTM height.
    fixes = gps[
        (gps[:, 0] >= t[0]) & (gps[:, 0] <= t[-1]) & (gps[:, 3] > 0) & (gps[:, 3] <= 12)
    ]
    if len(fixes) < 5:
        return None
    idx = np.searchsorted(t, fixes[:, 0]).clip(1, len(t) - 1)
    fixes = fixes[t[idx] - t[idx - 1] < 1.5]
    if len(fixes) < 5:
        return None
    xy = interp1d(t, points[:, :2], axis=0)(fixes[:, 0])
    unit = np.pi * 6378137 / 180
    dest = np.column_stack(
        (
            (fixes[:, 2] - origin["lon"]) * unit * np.cos(np.radians(origin["lat"])),
            (fixes[:, 1] - origin["lat"]) * unit,
        )
    )
    sigma = np.maximum(1.0, fixes[:, 3])
    # Complex multiplication represents a proper horizontal rotation and scale.
    z = xy[:, 0] + 1j * xy[:, 1]
    obs = dest[:, 0] + 1j * dest[:, 1]

    def residual(x):
        d = (complex(*x[:2]) * z + complex(*x[2:]) - obs) / sigma
        return np.column_stack((d.real, d.imag)).ravel()

    initial = [1.0, 0.0, *np.median(dest, axis=0)]
    fit = least_squares(residual, initial, loss="soft_l1")
    keep = np.linalg.norm(residual(fit.x).reshape(-1, 2), axis=1) < 2.5
    if keep.sum() < max(5, 0.75 * len(fixes)):
        return None
    a = np.column_stack((z[keep], np.ones(keep.sum()))) / sigma[keep, None]
    if np.linalg.matrix_rank(a) < 2:
        return None
    factor, offset = np.linalg.lstsq(a, obs[keep] / sigma[keep], rcond=None)[0]
    if fixed_scale and abs(factor) > 1e-7:
        if abs(abs(factor) / fixed_scale - 1) > 0.25:
            raise ValueError("GPS e misure metriche incompatibili")
        factor *= fixed_scale / abs(factor)
        offset = np.average(obs[keep] - z[keep] * factor, weights=1.0 / sigma[keep]**2)
    errors = np.abs(z[keep] * factor + offset - obs[keep])
    span = abs(factor) * np.max(abs(z[keep] - np.mean(z[keep]))) * 2
    rms = float(np.mean(errors**2) ** 0.5)
    if (
        span < max(12, 6 * np.median(sigma[keep]))
        or rms > min(5.0, span * 0.12)
        or abs(factor) < 1e-7
    ):
        return None
    return (
        abs(factor),
        Rotation.from_euler("z", np.angle(factor)),
        [offset.real, offset.imag],
        rms,
        int(keep.sum()),
    )


def terrain(grid, xy):
    x, y = (np.array(xy) - [grid["x_min"], grid["y_min"]]) / grid["step_m"]
    if not 0 <= x < grid["nx"] - 1 or not 0 <= y < grid["ny"] - 1:
        return None
    i, j = int(x), int(y)
    vals = np.array(grid["values_cm"], float)[j : j + 2, i : i + 2] / 100
    if not np.all(np.isfinite(vals)) or vals.min() <= 0:
        return None
    return float(np.array([1 - y + j, y - j]) @ vals @ [1 - x + i, x - i])


def barometric_motion(t, pressure):
    # Median windows suppress individual pressure spikes. Limit the length
    # because slow weather changes and indoor pressure steps mimic elevation.
    if len(pressure) < 30 or t[-1] - t[0] > 180 or not np.all(pressure[:, 1] > 0):
        return None
    stamps = pressure[:, 0]
    lo = np.searchsorted(stamps, t - 0.5)
    hi = np.searchsorted(stamps, t + 0.5)
    if np.min(hi - lo) < 3:
        return None
    p = np.array([np.median(pressure[a:b, 1]) for a, b in zip(lo, hi, strict=True)])
    return 44330 * (1 - (p / np.median(p[:3])) ** 0.1903)


def barometric_scale(z, dz):
    # Only use a substantial, repeated climb/descent, never a one-way trend.
    if dz is None or np.ptp(dz) < 4 or len(z) < 24:
        return None
    scales = []
    for x, y in zip(np.array_split(z, 2), np.array_split(dz, 2), strict=True):
        if np.ptp(y) < 3 or np.ptp(x) < 1e-6:
            return None
        a, b = np.polyfit(x, y, 1)
        if a <= 0 or np.mean((x * a + b - y) ** 2) ** 0.5 > 0.35:
            return None
        scales.append(a)
    if (dz[len(z) // 2] - dz[0]) * (dz[-1] - dz[len(z) // 2]) >= 0 or max(
        scales
    ) > 1.15 * min(scales):
        return None
    return float(np.mean(scales))


def measured_scale(t, points, baselines):
    """Use only bracketed marker times, never extrapolate across a tracking gap."""
    estimates = []
    for a, b, meters in baselines:
        if not (t[0] <= a < b <= t[-1] and np.isfinite(meters) and meters > 0):
            continue
        indices = np.searchsorted(t, [a, b]).clip(1, len(t) - 1)
        if max(t[indices] - t[indices - 1]) > 0.8:
            continue
        start, end = interp1d(t, points, axis=0)([a, b])
        distance = np.linalg.norm(end - start)
        if distance > 1e-6:
            estimates.append(meters / distance)
    if not estimates:
        return None
    if max(estimates) > 1.15 * min(estimates):
        raise ValueError("Le distanze tra marker danno scale incompatibili")
    return float(np.median(estimates))


def camera_motion(frames):
    """Signed displacement from the previous pose in its horizontal heading."""
    for prev, cur in itertools.pairwise(frames):
        d = np.subtract(cur["center"], prev["center"])
        x, y = prev["forward"][:2]
        length = np.hypot(x, y)
        dt = (cur["pts_us"] - prev["pts_us"]) * 1e-6
        cur["motion"] = {
            "dt_s": dt,
            "gap": dt > 1,
            "straight_m": float(np.linalg.norm(d)),
            "up_m": float(d[2]),
            "forward_m": float((d[0] * x + d[1] * y) / length)
            if length > 0.2
            else None,
            "right_m": float((d[0] * y - d[1] * x) / length) if length > 0.2 else None,
        }


def fuse(poses, pts, data, rotation):
    if len(poses) < 8:
        raise ValueError("Troppi pochi fotogrammi localizzati")
    times = np.array([(pts[p[0]] - pts[0]) * 1e-6 for p in poses])
    centers = np.array([p[1] for p in poses])
    cameras = Rotation.from_matrix(np.array([p[2] for p in poses]))
    lag = synchronize(times, cameras, data["gyro"])
    t = times + lag
    diagnostics = {
        "offset_s": lag,
        "accel": data["accel_source"],
        "gyro": data["gyro_source"],
        "gps_samples": len(data["gps"]),
    }
    align, attitude, q = orientation(data, t, cameras, rotation, diagnostics)
    points = align.apply(centers - centers[0])
    measured = measured_scale(t, points, data.get("baselines", []))
    diagnostics["marker_scale"] = measured
    tags = copy.deepcopy(data.get("apriltag", {}))
    tag_scale = tags.get("scale")
    if tags:
        diagnostics["apriltag"] = tags
    if tag_scale and measured and abs(measured / tag_scale - 1) > 0.15:
        raise ValueError("Scala AprilTag incompatibile con gli spostamenti misurati")
    measured = tag_scale or measured
    imu = inertial_scale(t, points, data["accel"], attitude, q)
    diagnostics["imu_scale"] = imu
    dz = barometric_motion(t, data["pressure"])
    baro = barometric_scale(points[:, 2], dz)
    diagnostics["barometer_scale"] = baro
    with gzip.open(GROUND) as f:
        grid = json.load(f)
    gps = gps_fit(t, points, data["gps"], grid["origin"], measured)
    frame = "relative"
    if gps:
        scale, yaw, offset, rms, count = gps
        diagnostics.update(gps_rms_m=rms, gps_used=count)
        if imu and abs(imu / scale - 1) > 0.25:
            raise ValueError("GPS e IMU danno scale incompatibili")
        points = yaw.apply(points) * scale
        align = yaw * align
        points[:, :2] += offset
        frame = "campus_xy"
    elif measured or imu or baro:
        scale = measured or imu or baro
        points *= scale
    else:
        raise ValueError(
            "Scala non osservabile. Riprendi tag fissi da più posizioni o misura la distanza tra due posizioni della lente."
        )
    if measured and any(s and abs(s / measured - 1) > 0.25 for s in (scale, imu)):
        raise ValueError("Scala dei marker incompatibile con GPS o IMU")
    speed = np.linalg.norm(np.diff(points, axis=0), axis=1) / np.diff(t)
    if max(speed) > 25 or not np.isfinite(points).all():
        raise ValueError("Traiettoria discontinua o non valida")
    if baro and abs(baro / scale - 1) > 0.25:
        raise ValueError(
            "Dislivello barometrico incompatibile con la scala ricostruita"
        )
    if dz is not None:
        delta = dz - points[:, 2]
        diagnostics["barometer_mad_m"] = float(np.median(abs(delta - np.median(delta))))
    diagnostics["scale_m_per_unit"] = float(scale)
    for tag in tags.get("tags", {}).values():
        corners = align.apply(np.array(tag.pop("corners_units")) - centers[0]) * scale + points[0]
        tag["corners_m"] = corners.tolist()
        tag["center_m"] = corners.mean(axis=0).tolist()
    rotations = (align * cameras).as_matrix()
    frames = [
        {
            "index": i,
            "pts_us": pts[i],
            "center": center.tolist(),
            "right": r[:, 0].tolist(),
            "forward": r[:, 2].tolist(),
            "support": n,
            "median_track_error_px": err,
        }
        for (i, _, _, n, err), center, r in zip(poses, points, rotations, strict=True)
    ]
    camera_motion(frames)
    return {
        "reference": frame,
        "source": "gps"
        if gps
        else "apriltag"
        if tag_scale
        else "markers"
        if measured
        else "inertial"
        if imu
        else "pressure",
        "frames": frames,
        "diagnostics": diagnostics,
    }
