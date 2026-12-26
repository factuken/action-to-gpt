#!/usr/bin/env python3
"""Offline regression cases for the semantic dispatcher and decision contract."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "action-to-gpt" / "scripts"))
from actionlib.common import Invalid, read
from actionlib.plan import validate
from actionlib.route import choose, routes


def main():
    failures = []
    checks = 0
    for case in read(ROOT / "evals" / "routing.json"):
        got = choose(case["tags"], case.get("discipline"))[0]
        checks += 1
        if got != case["expected"]:
            failures.append({"id": case["id"], "actual": got, "expected": case["expected"]})
    montage = [
        {"start": a, "end": a + 20, "evidence": [tag], "note": note}
        for a, tag, note in [
            (0, "clay_court", "Return"),
            (20, "corridor", "Cutaway"),
            (40, "backboard", "Bank"),
        ]
    ]
    result = routes(montage, 60)
    checks += 1
    if [r["skill"] for r in result] != [
        "action-to-gpt-tennis",
        "action-to-gpt-foley",
        "action-to-gpt-basketball",
    ]:
        failures.append({"id": "montage"})
    timeline = {"sha256": "test", "frames": 60, "samples": [i * 1600 for i in range(61)]}
    for kind, family, ok in [
        ("clean", "impact", True),
        ("block", "block", True),
        ("glance", "brush", True),
        ("miss", "air", True),
        ("miss", "impact", False),
        ("block", "impact", False),
        ("covered", "impact", False),
        ("uncertain", "impact", False),
        ("engine", "engine", True),
        ("step", "steps", True),
        ("bed", "ambience", True),
        ("clean", "air", False),
    ]:
        checks += 1
        p = {
            "version": 1,
            "source_sha256": "test",
            "assets": {"take": {"origin": "local", "family": family}},
            "events": [
                {
                    "id": "event",
                    "frame": 8,
                    "asset": "take",
                    "anchor_ms": 200,
                    "note": "Test observation",
                    "kind": kind,
                }
            ],
        }
        try:
            validate(p, timeline)
            got = True
        except Invalid:
            got = False
        if got != ok:
            failures.append({"id": kind + "-" + family, "accepted": got, "expected": ok})
    print(
        json.dumps(
            {"checks": checks, "failures": failures, "scope": "routing and contracts only"},
            indent=2,
        )
    )
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
