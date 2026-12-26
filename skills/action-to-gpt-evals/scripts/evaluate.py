#!/usr/bin/env python3
"""Local checks for one render. No provider, uploads, regeneration or remote judge."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "action-to-gpt" / "scripts"))
import numpy as np
from actionlib.audio import db, gain, load_wav, ms, rms, true_peak
from actionlib.common import RATE, decode, read, require, video_info, write
from actionlib.delivery import check_video, inputs, payload
from actionlib.plan import CONTACTS, validate
from scipy import signal


def drift(reference, decoded):
    """Estimate local delay in energetic windows. Silence cannot prove synchronization."""
    require(abs(len(reference) - len(decoded)) <= ms(24), "Decoded duration mismatch")
    n = min(len(reference), len(decoded))
    size = min(n, ms(240))
    delays = []
    correlations = []
    for start in np.unique(np.linspace(0, n - size, 9).astype(int)):
        x = reference[start : start + size]
        y = decoded[start : start + size]
        ch = int(np.argmax(np.sum(x * x, axis=0)))
        a = x[:, ch].astype(float)
        b = y[:, ch].astype(float)
        if rms(a) < 1.0e-5:
            continue
        a -= np.mean(a)
        b -= np.mean(b)
        corr = signal.correlate(b, a, method="fft")
        center = len(a) - 1
        margin = min(center, ms(60))
        offsets = corr[center - margin : center + margin + 1]
        i = int(np.argmax(offsets))
        delays.append((i - margin) * 1000 / RATE)
        correlations.append(float(offsets[i]) / max(1.0e-15, np.linalg.norm(a) * np.linalg.norm(b)))
    return {
        "windows": len(delays),
        "max_abs_delay_ms": round(max(map(abs, delays)), 4) if delays else None,
        "min_correlation": round(min(correlations), 5) if correlations else None,
    }


def compare_truth(truth, report, meta):
    """Use independent picture annotations. A cue map cannot serve as its own ground truth."""
    require(truth.get("source_sha256") == meta["sha256"], "Wrong annotated source")
    expected = truth.get("decisions")
    require(isinstance(expected, list) and expected, "Add independently reviewed decisions")
    used = set()
    issues = []
    for event in expected:
        f = event["frame"]
        require(type(f) is int and 0 <= f < meta["frames"], "Invalid annotation frame")
        allowed = event["allow"]
        require(isinstance(allowed, list) and allowed, "Missing allowed kinds")
        matches = [
            c
            for c in report["events"]
            if c["id"] not in used
            and c["kind"] in allowed
            and abs(c["frame"] - f) <= 1
            and (not event.get("object") or c.get("object") == event["object"])
        ]
        if not matches:
            issues.append({"frame": f, "reason": "missing or incorrect decision", "allow": allowed})
            continue
        candidate = min(matches, key=lambda c: abs(c["frame"] - f))
        used.add(candidate["id"])
        if candidate["kind"] in CONTACTS:
            stamp = meta["samples"][f]
            window = max(ms(20), meta["samples"][f + 1] - stamp)
            if abs(candidate["peak_sample"] - stamp) > window:
                issues.append({"frame": f, "reason": "contact outside annotation window"})
    for event in report["events"]:
        if event["kind"] in CONTACTS and event["id"] not in used:
            issues.append({"id": event["id"], "reason": "unmatched impact"})
    return issues


def evaluate(work, name, truth=None):
    meta, folder, report = inputs(work, name)
    plan = read(folder / "plan.json")
    validate(plan, meta)
    require(
        [c["id"] for c in sorted(plan["events"], key=lambda x: x["frame"])]
        == [c["id"] for c in report["events"]],
        "Rendered plan and report disagree",
    )
    failed, review = [], []
    mix = load_wav(folder / "mix.wav")
    effects = load_wav(folder / "effects.wav")
    original = load_wav(work / "bed.wav") * gain(report["master_db"])
    require(len(mix) == len(effects) == len(original) == meta["samples"][-1], "Wrong sample count")
    levels = {
        "mix_peak_dbtp_est": round(float(db(true_peak(mix))), 2),
        "effects_rms_dbfs": round(float(db(rms(effects))), 2),
        "limiter_db": report["max_reduction_db"],
    }
    if levels["mix_peak_dbtp_est"] > -1:
        failed.append("Insufficient true-peak margin in the master")
    if report["max_reduction_db"] > 3:
        review.append("Heavy peak reduction. Listen for softened attacks and background pumping.")
    if rms(effects) < 1.0e-7:
        review.append("No audible added layer. Confirm that a silent plan was intentional.")
    if meta["audio"] and rms(original) > 1.0e-6:
        mask = np.max(abs(effects), axis=1) < 1.0e-6
        if np.any(mask) and rms(original[mask]) > 1.0e-6:
            levels["unchanged_regions_db"] = round(
                float(db(rms(mix[mask]) / rms(original[mask]))), 2
            )
            if abs(levels["unchanged_regions_db"]) > 0.5:
                review.append("The original bed changed by more than 0.5 dB between cues.")
    for e in report["events"]:
        if e["kind"] not in CONTACTS:
            continue
        f = e["frame"]
        window = max(20, (meta["samples"][f + 1] - meta["samples"][f]) * 1000 / RATE)
        if abs(e["error_ms"]) > window:
            failed.append(f"{e['id']} has a displaced transient. Inspect the WAV selection.")
    if truth:
        failed.extend(compare_truth(read(truth), report, meta))
    else:
        review.append("Contact classification has no independent annotations.")
    exports = {}
    for mode, filename in (("delivery", "enhanced.mp4"), ("comparison", "comparison.mp4")):
        p = folder / mode / filename
        if not p.is_file():
            continue
        exports[mode] = check_video(p, meta)
        if mode == "delivery":
            same = payload(meta["source"], meta["video"]["index"]) == payload(p, 0)
            if not same:
                failed.append("The clean video's picture payload changed")
            target = mix
        else:
            from actionlib.comparison import matched_audio

            settings = read(folder / mode / "settings.json")
            require(settings["source_sha256"] == meta["sha256"], "Wrong comparison source")
            target = matched_audio(original, mix, settings["switch"], settings["sweep"])
        encoded = decode(p, video_info(p))
        metrics = drift(target, encoded)
        metrics["peak_dbtp_est"] = round(float(db(true_peak(encoded))), 2)
        exports[mode].update(metrics)
        if metrics["windows"] == 0:
            review.append(f"{mode}: too quiet to determine alignment")
        elif metrics["max_abs_delay_ms"] > 10 or metrics["min_correlation"] < 0.95:
            failed.append(f"{mode}: encoded audio differs from the intended mix")
        if metrics["peak_dbtp_est"] > -1:
            review.append(f"{mode}: recheck reconstructed peaks after encoding")
    return {
        "automatic": "fail" if failed else "pass",
        "listening": "pending",
        "levels": levels,
        "exports": exports,
        "failed": failed,
        "review": review,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("name")
    p.add_argument("--truth", type=Path)
    p.add_argument("--report", type=Path)
    a = p.parse_args()
    try:
        r = evaluate(a.work, a.name, a.truth)
        if a.report:
            write(a.report, r)
        print(json.dumps({**r, "failed": r["failed"][:6], "review": r["review"][:6]}, indent=2))
        sys.exit(1 if r["failed"] else 0)
    except (ValueError, KeyError, TypeError, IndexError, OSError) as e:
        print(f"Evaluation unavailable: {str(e)[:460]}", file=sys.stderr)
        sys.exit(2)
