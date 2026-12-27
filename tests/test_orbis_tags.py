"""Known-scale virtual rail. Only synthetic projections of the public kit."""
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from tools.orbis_tags import measure, triangulate


class MetricTags(unittest.TestCase):
    def test_real_kit_projection(self):
        lens = dict(fx=800., fy=800., cx=480., cy=240., k=0.)
        # 160 mm at 1.6 m → 80 pixels. Centres are 640 mm apart.
        kit = Path(__file__).resolve().parents[1] / "data/calibration/print_kit_a4"
        markers = []
        for i in range(2):
            sheet = cv2.imread(str(kit / f"A4_0{i+1}_apriltag_id0{i}.png"), 0)
            px = sheet.shape[1] / 210
            black = sheet[round(48*px):round(208*px), round(25*px):round(185*px)]
            markers.append(cv2.resize(black, (80, 80), interpolation=cv2.INTER_AREA))
        with tempfile.TemporaryDirectory() as tmp:
            images = Path(tmp)
            poses = []
            for i, x in enumerate(range(-240, 241, 80)):
                frame = np.full((480, 960), 255, np.uint8)
                for marker, center in zip(markers, (320, 640)):
                    u = center - x
                    frame[200:280, u-40:u+40] = marker
                cv2.imwrite(str(images / f"{i:09}.jpg"), frame)
                poses.append((i, np.array([x/250., 0, 0]), np.eye(3)))
            meta = {"apriltag_side_m": .16, "apriltag_00_01_m": .64}
            result = measure(images, poses, lens, meta)
            self.assertAlmostEqual(result["scale"], .5, delta=.005)
            self.assertIn("pair_scale", result)
            self.assertEqual(len(result["tags"]), 2)
            self.assertFalse(measure(images, poses[:2], lens, meta)["tags"])
            with self.assertRaisesRegex(ValueError, "incompatibili"):
                measure(images, poses, lens, dict(meta, apriltag_00_01_m=2.0))

    def test_rotation_only_is_not_depth(self):
        rays = np.array([[-1,-1,10],[1,-1,10],[1,1,10],[-1,1,10]], float)
        self.assertIsNone(triangulate([(i, np.zeros(3), rays) for i in range(6)], 800))
