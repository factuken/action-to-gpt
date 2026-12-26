"""Offline contract checks. No network access or provider calls."""

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "action-to-gpt" / "scripts"))
import numpy as np
from actionlib.audio import place
from actionlib.common import Invalid, read
from actionlib.comparison import curve, matched_audio, position
from actionlib.plan import validate
from actionlib.route import routes


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.meta = {"sha256": "example", "frames": 60, "samples": [i * 1600 for i in range(61)]}
        self.plan = {
            "version": 1,
            "source_sha256": "example",
            **read(ROOT / "examples" / "boxing.json"),
        }

    def test_example(self):
        validate(self.plan, self.meta)

    def test_pending_mark_in_request_only(self):
        self.plan["events"][0]["anchor_ms"] = None
        validate(self.plan, self.meta, draft=True)
        with self.assertRaises(Invalid):
            validate(self.plan, self.meta)

    def test_impossible_or_unsafe_combinations(self):
        for patch in (
            {"kind": "uncertain"},
            {"kind": "miss"},
            {"kind": "clean"},
            {"frame": 60},
            {"frame": -1},
            {"frame": True},
            {"strength": float("nan")},
            {"rate": 0},
            {"trim_db": 12},
            {"offset_ms": 19},
            {"end_ms": 110},
            {"start_ms": 520},
            {"pan": 1.2},
            {"rate_hz": 9},
            {"asset": "../other"},
        ):
            plan = copy.deepcopy(self.plan)
            plan["events"][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(Invalid):
                validate(plan, self.meta)

    def test_double_count(self):
        cue = self.plan["events"][0]
        self.plan["events"].append({**cue, "id": "same-punch"})
        with self.assertRaises(Invalid):
            validate(self.plan, self.meta)
        self.plan["events"][-1]["object"] = "other-hand"
        validate(self.plan, self.meta)

    def test_unknown_source(self):
        self.plan["source_sha256"] = "other"
        with self.assertRaises(Invalid):
            validate(self.plan, self.meta)

    def test_nonuniform_clock(self):
        # This synthetic source has successive frame lengths of 20, 80 and 40 ms.
        meta = {"samples": [0, 960, 4800, 6720], "frames": 3}
        x = np.zeros((2500, 1))
        x[480, 0] = 0.5
        cue = {
            "id": "test",
            "kind": "block",
            "asset": "tap",
            "frame": 2,
            "anchor_ms": 10,
            "start_ms": 5,
            "rate": 1.25,
            "note": "The pad compresses.",
        }
        row, layer = place(cue, {"tap": x}, meta, np.zeros((6720, 2)), 0)
        self.assertEqual(row["start"] + np.argmax(abs(layer[:, 0])), 4800)

    def test_scene_coverage(self):
        def scene(a, b):
            return {"start": a, "end": b, "note": "Shoe on tile", "evidence": ["shoe"]}

        for invalid in (
            [scene(1, 60)],
            [scene(0, 54)],
            [scene(0, 35), scene(34, 60)],
            [scene(0, 26), scene(29, 60)],
        ):
            with self.assertRaises(Invalid):
                routes(invalid, 60)


class CompareTests(unittest.TestCase):
    def test_matched_bed_and_direction(self):
        seconds = np.linspace(0, 5, 241)
        frac = position(seconds, 2.5, 1.2)
        self.assertAlmostEqual(float(frac[0]), 0.8)
        self.assertAlmostEqual(float(frac[120]), 0.5)
        self.assertEqual(float(frac[-1]), 0)
        self.assertTrue(np.all(np.diff(frac) <= 0))
        self.assertAlmostEqual(float(curve(2.5, 2.5, 1.2)), 0.5)
        source = np.random.default_rng(33).normal(0, 0.1, (240000, 2))
        self.assertTrue(np.array_equal(matched_audio(source, source, 2.5, 1.2), source))

    def test_one_second_revision(self):
        t = np.arange(240000) / 48000
        a = curve(t, 2.5, 1.2)
        b = curve(t, 3.5, 1.2)
        np.testing.assert_allclose(a[:-48000], b[48000:], atol=1.0e-12)
