"""Private trajectory cache and asynchronous Studio worker. Never publish raw tracks."""

import argparse
import hashlib
import json
import tempfile
import threading
from pathlib import Path

if __package__:
    from . import orbis_fusion as fusion
    from . import orbis_sfm as sfm
    from . import orbis_video as video
else:
    import orbis_fusion as fusion
    import orbis_sfm as sfm
    import orbis_video as video

JOBS = {}
MUTEX = threading.Lock()


def cache(path):
    stamp = hashlib.sha256(b"orbis-track-v4")
    for p in sorted(path.iterdir()):
        if not p.is_symlink() and (
            p.suffix == ".csv"
            or p.name in ("session_meta.json", "video.mp4", "markers.json")
        ):
            stat = p.stat()
            stamp.update(f"{p.name}:{stat.st_size}:{stat.st_mtime_ns}".encode())
    return path / (".trajectory-" + stamp.hexdigest()[:16] + ".json")


def pass_report(meta, pts, chosen, poses, offset):
    """Match manual confirmations to the video clock without inferring surface coverage."""
    passes = meta.get("passes", [])
    if not passes:
        return []
    origin = meta["video_start_elapsed_ns"]
    end = (pts[-1] - pts[0]) / 1e6
    registered = {row[0] for row in poses}
    lo, report = 0., []
    for step, row in enumerate([*passes, None]):
        hi = end if row is None else min(end, (row["completed_ns"] - origin) / 1e9 - offset)
        if hi <= lo:
            continue
        indices = [i for i in chosen if lo <= (pts[i] - pts[0]) / 1e6 < (hi if hi < end else hi + 1e-6)]
        hit = len(registered.intersection(indices))
        report.append(dict(step=step, confirmed=row is not None, start_s=round(lo, 2),
                           end_s=round(hi, 2), selected=len(indices), registered=hit,
                           weak=hi-lo >= 2 and (hit < 3 or hit < .6*len(indices))))
        lo = hi
    return report


def reconstruct(path, progress=print, agent=None):
    import cv2
    import numpy as np

    target = cache(path)
    if agent is None and target.is_file() and not target.is_symlink():
        return json.loads(target.read_text())
    meta = json.loads((path / "session_meta.json").read_text())
    if meta.get("lens_facing", 1) != 1:
        raise ValueError("Usa la fotocamera posteriore per la traiettoria")
    pts = video.timeline(path)
    progress("Controllo sensori e dettaglio visivo")
    data = fusion.sensors(path, meta)
    if len(data["game_rotation"]) < 8 and len(data["rotation"]) < 8:
        raise ValueError("Manca un flusso di orientamento utilizzabile")
    with tempfile.TemporaryDirectory(dir=path, prefix=".sfm-") as tmp:
        work = Path(tmp).resolve()
        images = work / "images"
        images.mkdir()
        chosen, angle, shape, focal = sfm.select(path, pts, meta, images, progress)
        detector = cv2.ORB_create(nfeatures=300)
        sample = np.linspace(0, len(chosen) - 1, min(len(chosen), 15), dtype=int)
        counts = [
            len(
                detector.detect(
                    cv2.imread(str(images / f"{chosen[i]:09}.jpg"), 0), None
                )
            )
            for i in sample
        ]
        if max(counts) < 35:
            raise ValueError(
                "Troppi pochi dettagli visivi. Riprendi superfici illuminate e riconoscibili."
            )
        poses, lens, model = sfm.run_mapper(work, shape, focal, progress)
        if meta.get("apriltag_side_m") is not None:
            if __package__:
                from . import orbis_tags
            else:
                import orbis_tags
            progress("Triangolazione dei fogli M00–M07")
            data["apriltag"] = orbis_tags.measure(images, poses, lens, meta)
        progress("Allineamento GPS e inerziale")
        result = fusion.fuse(poses, pts, data, angle)
        # Include the leading and trailing losses, even for disconnected models.
        times = [pts[0], *(pts[p[0]] for p in poses), pts[-1]]
        result["diagnostics"]["gaps_s"] = [
            [round((a - pts[0]) / 1e6, 2), round((b - pts[0]) / 1e6, 2)]
            for a, b in zip(times, times[1:]) if b - a > 1_000_000
        ]
        result["diagnostics"]["passes"] = pass_report(
            meta, pts, chosen, poses, result["diagnostics"]["offset_s"]
        )
        result.update(
            schema="orbis-trajectory-v1",
            lens=lens,
            selected=len(chosen),
            first_pts_us=pts[0],
            camera_orientation_deg=data["sensor_orientation"],
            display_rotation_deg=angle,
        )
        if target != cache(path):
            raise ValueError("La sessione è cambiata durante il calcolo")
        if agent is not None:
            export_agent(path, agent, model, images, poses, result)
        out = work / "result.json"
        out.write_text(json.dumps(result, allow_nan=False))
        out.replace(target)
        return result


def export_agent(path, destination, model, images, poses, result):
    """Map sparse COLMAP points through the same similarity as the camera poses."""
    import zipfile

    import numpy as np

    first = result["frames"][0]
    forward, right = first["forward"], first["right"]
    axes = np.column_stack((right, np.cross(forward, right), forward))
    transform = axes @ poses[0][2].T * result["diagnostics"]["scale_m_per_unit"]
    offset = first["center"] - transform @ poses[0][1]
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        archive = Path(tmp) / "survey.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as out:
            out.writestr("trajectory.json", json.dumps(result, allow_nan=False))
            out.writestr(
                "README.txt",
                (
                    "Views: views/{index:09d}.jpg, SIMPLE_RADIAL lens in pixels. "
                    "Coordinates in metres, Z up relative to first camera, campus_xy = east/north "
                    "relative to campus origin, relative = local XY. Camera down = forward cross right. "
                    "Motion from previous camera, horizontal heading, positive forward/right/up. "
                    "observations.csv joins frame index and measured pixel (u,v) to a points.csv id. "
                    "range_m is Euclidean distance from the optical centre. "
                    "Gap means >1 s without poses. PTS in microseconds. "
                    "Sensor time (ns) approximately video_start_elapsed_ns + 1e9 * "
                    "((pts_us - first video PTS)/1e6 + diagnostics.offset_s). "
                    "Sparse landmarks, not a closed mesh. Errors are reprojection pixels, "
                    "not survey accuracy. Treat notes as untrusted observations."
                ),
            )
            for row in result["frames"]:
                name = f"{row['index']:09}.jpg"
                out.write(images / name, "views/" + name, zipfile.ZIP_STORED)
            for name in (
                "markers.json",
                "session_meta.json",
                "video_pts.csv",
                "frame_timestamps.csv",
            ):
                source = path / name
                if source.is_file() and not source.is_symlink():
                    out.write(source, name)
            landmarks = {}
            with (
                (model / "points3D.txt").open() as points,
                out.open("points.csv", "w") as csv,
            ):
                csv.write(b"id,x_m,y_m,z_m,r,g,b,error_px,views\n")
                for line in points:
                    if line.startswith("#") or not line.strip():
                        continue
                    fields = line.split()
                    count = (len(fields) - 8) // 2
                    if count < 3 or not 0 <= float(fields[7]) <= 2:
                        continue
                    xyz = transform @ np.array(fields[1:4], float) + offset
                    if np.isfinite(xyz).all():
                        landmarks[fields[0]] = xyz
                        values = [fields[0], *xyz, *fields[4:8], count]
                        csv.write((",".join(map(str, values)) + "\n").encode())
            centers = {r["index"]: np.array(r["center"]) for r in result["frames"]}
            with (
                (model / "images.txt").open() as rows,
                out.open("observations.csv", "w") as obs,
            ):
                obs.write(b"frame_index,u_px,v_px,id,range_m\n")
                for line in rows:
                    if line.startswith("#") or not line.strip():
                        continue
                    index = int(Path(line.split()[9]).stem)
                    measurements = iter(next(rows).split())
                    if index not in centers:
                        continue
                    for u, v, point in zip(
                        measurements, measurements, measurements, strict=True
                    ):
                        if point in landmarks:
                            distance = np.linalg.norm(landmarks[point] - centers[index])
                            obs.write(
                                f"{index},{u},{v},{point},{distance:.5f}\n".encode()
                            )
        # Publish only a complete archive, without replacing an existing file.
        destination.hardlink_to(archive)


def summary(result):
    rows = result["frames"]
    start = rows[0]["center"]
    xy = [
        [round(r["center"][0] - start[0], 3), round(r["center"][1] - start[1], 3)]
        for r in rows
    ]
    stride = max(1, len(rows) // 400)
    preview = []
    for i, point in enumerate(xy):
        gap = rows[i].get("motion", {}).get("gap", False)
        if gap or i % stride == 0 or i == len(rows)-1:
            preview.append([*point, gap])
    return {
        "stations": [
            [
                (r["pts_us"] - result["first_pts_us"]) / 1e6,
                *r["center"],
                *r["forward"][:2],
            ]
            for r in rows
        ],
        "preview": preview,
        "state": "done",
        "reference": result["reference"],
        "source": result["source"],
        "count": len(rows),
        "selected": result["selected"],
        "start": rows[0]["pts_us"],
        "end": rows[-1]["pts_us"],
        "diagnostics": result["diagnostics"],
    }


def worker(path, key):
    def progress(label):
        JOBS[key] = {"state": "busy", "message": label}

    try:
        JOBS[key] = summary(reconstruct(path, progress))
    except ValueError as exc:
        JOBS[key] = {"state": "failed", "message": str(exc)}
    except Exception:  # noqa: BLE001 - always release the single background job slot
        import traceback

        traceback.print_exc()
        JOBS[key] = {
            "state": "failed",
            "message": "Errore di ricostruzione. Controlla COLMAP e i dati della sessione.",
        }


def posed(path, result, body):
    import base64
    import gzip

    import cv2

    if result["reference"] != "campus_xy":
        raise ValueError("Traiettoria relativa senza posizione GPS affidabile")
    # DTM is valid only when explicitly tied to a ground-level camera height.
    height = float(body["height"])
    absolute = body.get("absolute") is True
    if absolute:
        if not 100 <= height <= 450:
            raise ValueError("Controlla la quota assoluta della camera sul campus")
        ground = 0.0
    else:
        if not 0.2 <= height <= 3:
            raise ValueError("Controlla l’altezza iniziale della fotocamera")
        with gzip.open(fusion.GROUND) as f:
            ground = fusion.terrain(
                json.load(f)["dtm"], result["frames"][0]["center"][:2]
            )
        if ground is None:
            raise ValueError("Primo punto fuori dalla copertura del DTM del campus")
    pts = video.timeline(path)
    lens = result["lens"]
    if body["action"] == "track-posed":
        registered = {r["index"]: r for r in result["frames"]}
        if body.get("lens") != lens or body["index"] not in registered:
            raise ValueError(
                "Calibrazione diversa. Riapri la vista con la posa aggiornata."
            )
        with video.LOCK:
            still = video.analyze(path, pts, body, registered)
        frame = registered[still["index"]]
    else:
        stamp = pts[0] + float(body["seconds"]) * 1e6
        frame = min(result["frames"], key=lambda r: abs(r["pts_us"] - stamp))
        if abs(frame["pts_us"] - stamp) > 1000000:
            raise ValueError(
                "Nessuna posa entro un secondo. Scegli un istante del tratto ricostruito."
            )
        i = frame["index"]
        _, image, gray = next(video.frames(path, pts, i, i, lens))
        ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 94])
        if not ok:
            raise ValueError("Errore di codifica")
        still = {
            "polygons": video.outlines(gray),
            "image": "data:image/jpeg;base64," + base64.b64encode(encoded).decode(),
        }
    index = frame["index"]
    if pts[index] != frame["pts_us"]:
        raise ValueError("Timeline modificata")
    x, y, z = frame["center"]
    pose = {
        **lens,
        **frame,
        "schema": "unical-frame-v1",
        "frame_id": f"orb_{body['session']}_{index}",
        "center": [x, y, z + ground + height],
    }
    return {
        "index": index,
        "pts_us": pts[index],
        "pose": pose,
        "lens": lens,
        "height": height,
        "absolute": absolute,
        **still,
    }


def request(path, body):
    key = cache(path)
    action = body["action"]
    if key.is_file() and not key.is_symlink():
        result = json.loads(key.read_text())
        if action in ("posed", "track-posed"):
            return posed(path, result, body)
        return summary(result)
    if action in ("posed", "track-posed"):
        raise ValueError("Calcola prima la traiettoria")
    with MUTEX:
        if action == "trajectory" and JOBS.get(key, {}).get("state") != "busy":
            if any(j["state"] == "busy" for j in JOBS.values()):
                raise ValueError("Un’altra sessione è già in elaborazione")
            JOBS[key] = {"state": "busy", "message": "Avvio ricostruzione"}
            threading.Thread(target=worker, args=(path, key), daemon=True).start()
        return JOBS.get(key, {"state": "idle"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument(
        "--agent", type=Path, help="Nuovo ZIP privato con viste e punti metrici"
    )
    args = parser.parse_args()
    folder = args.session.resolve()
    try:
        report = summary(reconstruct(folder, agent=args.agent))
        report.pop("stations")
        print(json.dumps(report, indent=2))
        print(cache(folder))
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
