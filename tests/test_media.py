"""Temporary, deterministic signal fixtures. All media stays in the test sandbox."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "action-to-gpt" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "action-to-gpt-evals" / "scripts"))
from actionlib.audio import load_wav, mix
from actionlib.common import Invalid, digest, read, write
from actionlib.comparison import compare
from actionlib.delivery import export
from actionlib.inspect_video import inspect, sheet
from actionlib.plan import prepare
from actionlib.route import route
from evaluate import evaluate


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class MediaTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.work = self.root / "private session"
        self.source = self.root / "input with spaces.mp4"

    def stage(self, silent=False, fps="25"):
        args = [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-n",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=duration=2:size=640x360:rate={fps}",
        ]
        if not silent:
            args += [
                "-f",
                "lavfi",
                "-i",
                "anoisesrc=duration=2:amplitude=0.025:sample_rate=48000:seed=9",
                "-c:a",
                "aac",
            ]
        subprocess.run(
            [
                *args,
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                str(self.source),
            ],
            check=True,
        )
        self.fingerprint = digest(self.source)
        result = inspect(self.source, self.work, tiles=4)
        self.assertEqual(result["audio_tracks"], 0 if silent else 1)
        self.assertTrue((self.work / result["overview"][0]).exists())
        observations = self.work / "observations.json"
        observations.write_text(
            '[{"start":0,"end":'
            + str(result["frames"])
            + ',"evidence":["boxing_gloves"],"note":"Calibration for a contact."}]'
        )
        route(self.work)
        plan = read(self.work / "plan.json")
        plan["assets"] = {"left": {"origin": "local", "family": "impact"}}
        plan["events"] = [
            {
                "id": "first",
                "frame": 9,
                "kind": "clean",
                "asset": "left",
                "anchor_ms": 50,
                "note": "Calibration marker.",
            },
            {"id": "none", "frame": 18, "kind": "miss", "note": "No contact here."},
            {
                "id": "next",
                "frame": 33,
                "kind": "clean",
                "asset": "left",
                "anchor_ms": 50,
                "note": "Second marker.",
            },
        ]
        # Replace the generated draft in the temporary fixture only.
        import json

        (self.work / "plan.json").write_text(json.dumps(plan))
        return result

    def take(self):
        x = np.zeros(4800, dtype=np.float32)
        x[1200:1440] = np.random.default_rng(7).normal(0, 0.16, 240)
        wavfile.write(self.work / "assets" / "left.wav", 24000, x)

    def test_silent_input_and_no_overwrite(self):
        self.stage(silent=True)
        self.assertEqual(prepare(self.work)[2]["missing_local"], ["left"])
        with self.assertRaises(Invalid):
            mix(self.work, "first")
        self.take()
        mix(self.work, "first")
        with self.assertRaises(Invalid):
            mix(self.work, "first")
        mix(self.work, "softer", impact_db=-2)
        x = load_wav(self.work / "renders/first/effects.wav")
        y = load_wav(self.work / "renders/softer/effects.wav")
        self.assertLess(abs(x[17 * 1920 : 19 * 1920]).max(), 1e-7)
        self.assertAlmostEqual(20 * np.log10(abs(y).max() / abs(x).max()), -2.0, places=3)
        self.assertEqual(digest(self.source), self.fingerprint)

    def test_both_exports_and_bad_independent_label(self):
        self.stage()
        self.take()
        sheet(self.work, 6, 14, "impact", crop=(0.15, 0.1, 0.65, 0.75))
        mix(self.work, "cut")
        self.assertTrue(export(self.work, "cut")["matching_video_payload"])
        self.assertEqual(compare(self.work, "cut", 1, 0.8)["frames"], 50)
        truth = {
            "source_sha256": self.fingerprint,
            "decisions": [
                {"frame": 9, "allow": ["clean"]},
                {"frame": 18, "allow": ["miss"]},
                {"frame": 33, "allow": ["clean"]},
            ],
        }
        write(self.root / "ref.json", truth)
        good = evaluate(self.work, "cut", self.root / "ref.json")
        self.assertEqual(good["failed"], [])
        self.assertEqual(good["listening"], "pending")
        truth["decisions"][0]["allow"] = ["miss"]
        write(self.root / "wrong.json", truth)
        self.assertEqual(evaluate(self.work, "cut", self.root / "wrong.json")["automatic"], "fail")
        self.assertEqual(digest(self.source), self.fingerprint)

    def test_fractional_rate_and_modified_source(self):
        self.stage(silent=True, fps="30000/1001")
        meta = read(self.work / "timeline.json")
        self.assertEqual(meta["samples"][33], round(33 * 48000 * 1001 / 30000))
        self.take()
        mix(self.work, "sample")
        self.source.write_bytes(b"changed temporary fixture")
        with self.assertRaises(Invalid):
            export(self.work, "sample")
