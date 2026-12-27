import unittest

from tools.survey_server import _normalize_annotations


class SurveyPersistence(unittest.TestCase):
    def test_keep_pose_and_suppression_before_any_drawing(self):
        views = {
            "NE": {"photo": "private.png", "pose": {"frame": {"frame_id": "a"}}},
            "NW": {"hiddenRegions": ["roof"]},
            "S": {"unposed": True},
            "E": {"photo": "empty.png"},
        }
        buildings = {"a": {"views": views}, "b": {"revisions": [{"dir": "S"}]}}
        saved = _normalize_annotations({"buildings": buildings})["buildings"]
        self.assertEqual(set(saved["a"]["views"]), {"NE", "NW", "S"})
        self.assertNotIn("photo", saved["a"]["views"]["NE"])
        self.assertEqual(saved["b"]["revisions"], buildings["b"]["revisions"])

    def test_conflict_retains_previous_and_current_revision(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from tools import survey_server as srv
        with tempfile.TemporaryDirectory() as dest:
            path = Path(dest) / "annotations.json"
            original = {"updated_at":"old","buildings":{}}
            path.write_text(json.dumps(original))
            with patch.object(srv,"PRIV_DIR",Path(dest)), patch.object(srv,"ANNOTATIONS_PATH",path), \
                 patch.object(srv.build_survey_data,"main"):
                current = srv._save_survey({**original, "surfaces":[{"kind":"parking"}]})
                self.assertIsNone(srv._save_survey(original))
                self.assertEqual(json.loads(path.read_text()),current)
                history = list((Path(dest)/"annotation_history").glob("*.json"))
                self.assertEqual(len(history),1)
                self.assertEqual(json.loads(history[0].read_text()),original)

    def test_ground_translation_and_blank_rejection(self):
        import tempfile
        from pathlib import Path
        try:
            from tools import ground_match as gm
        except ImportError:
            self.skipTest("OpenCV unavailable")
        with tempfile.TemporaryDirectory() as dest:
            a,b = Path(dest)/"a.png", Path(dest)/"b.png"
            image = gm.np.random.default_rng(42).integers(0,256,(480,640),dtype="uint8")
            gm.cv2.imwrite(str(a), image)
            gm.cv2.imwrite(str(b), gm.np.roll(image, 12, axis=1))
            result = gm.match(a,b)
            self.assertAlmostEqual(result["matrix"][0][2],12/640,places=3)
            blank = Path(dest)/"blank.png"
            gm.cv2.imwrite(str(blank), image*0)
            self.assertIsNone(gm.match(a,blank))
