"""Short energy windows, precise waveform markers and a 48 kHz stereo mix."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile

from .common import (
    RATE,
    digest,
    identifier,
    number,
    pcm24,
    read,
    require,
    staging,
    wav,
    write,
)
from .plan import CONTACTS, DISTANCE, KINDS, SUSTAINED, asset_path, prepare


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-10))


def gain(x):
    return 10 ** (np.asarray(x) / 20)


def ms(x):
    return round(x * RATE / 1000)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if len(x) else 0.0


def true_peak(x):
    # Oversample bounded blocks with overlap, including between-sample peaks.
    peak = 0.0
    for left in range(0, len(x), RATE * 4):
        right = min(len(x), left + RATE * 4)
        begin = max(0, left - 64)
        z = signal.resample_poly(x[begin : right + 64], 4, 1, axis=0)
        region = z[4 * (left - begin) : 4 * (right - begin)]
        peak = max(peak, float(np.max(np.abs(region))))
    return peak


def measures(x):
    return {
        "rms_dbfs": round(float(db(rms(x))), 2),
        "peak_dbtp_est": round(float(db(true_peak(x))), 2),
        "samples": len(x),
        "silent": bool(rms(x) < 1e-7),
    }


def load_wav(path):
    rate, x = wavfile.read(str(path))
    require(x.ndim == 1 or (x.ndim == 2 and x.shape[1] <= 2), "Supply mono or stereo WAV")
    if x.dtype.kind == "i":
        x = x.astype(float) / float(2 ** (x.dtype.itemsize * 8 - 1))
    elif x.dtype == np.uint8:
        x = (x.astype(float) - 128) / 128
    else:
        x = x.astype(float)
    require(len(x) > 0 and np.isfinite(x).all(), "Empty or invalid audio")
    if x.ndim == 1:
        x = x[:, None]
    if rate != RATE:
        r = Fraction(RATE, rate)
        x = signal.resample_poly(x, r.numerator, r.denominator, axis=0)
    return x


def peaks(path, count=12):
    x = load_wav(path)
    result = measures(x)
    env = np.max(abs(x), axis=1)
    hop = ms(1)
    blocks = np.pad(env, (0, (-len(x)) % hop)).reshape(-1, hop).max(axis=1)
    indices = (
        signal.find_peaks(
            np.pad(blocks, (1, 1)), height=max(1e-6, blocks.max() * 0.065), distance=85
        )[0]
        - 1
    )
    selected = sorted(indices, key=lambda i: -blocks[i])[:count]
    marks = []
    for i in sorted(selected):
        # Offer candidates for inspection. A second reflection can also produce a peak.
        below = np.flatnonzero(blocks[max(0, i - 45) : i] < blocks[i] * 0.12)
        start = max(0, i - 45) + (int(below[-1]) + 1 if len(below) else 0)
        marks.append({"start_ms": start, "peak_ms": int(i), "dbfs": round(float(db(blocks[i])), 1)})
    return {**result, "candidates": marks}


def envelope(x, width):
    return np.sqrt(
        np.maximum(
            0,
            ndimage.uniform_filter1d(
                np.mean(np.square(x, dtype=np.float64), axis=1),
                min(ms(width), len(x)),
                mode="constant",
            ),
        )
    )


def place(cue, bank, meta, bed, impact_db):
    """Return a positioned one-shot and an auditable marker. No evidence is invented here."""
    f = cue["frame"]
    t = meta["samples"][f] + ms(cue.get("offset_ms", 0))
    kind = cue["kind"]
    row = {"id": cue["id"], "frame": f, "kind": kind, "sample": t, "audible": "asset" in cue}
    if "object" in cue:
        row["object"] = cue["object"]
    if "asset" not in cue:
        return row, None
    key = cue["asset"]
    raw = bank[key]
    lo = ms(cue.get("start_ms", 0))
    hi = ms(cue["end_ms"]) if "end_ms" in cue else len(raw)
    anchor = ms(cue["anchor_ms"])
    require(0 <= lo <= anchor < hi <= len(raw), f"{key} has invalid sample marks for {cue['id']}")
    x = raw[lo:hi].copy()
    require(len(x) >= ms(5), f"Select a longer sound from {key}")
    speed = Fraction(str(cue.get("rate", 1))).limit_denominator(250)
    if speed != 1:
        x = signal.resample_poly(x, speed.denominator, speed.numerator, axis=0)
    pivot = round((anchor - lo) / speed)
    start = t - pivot
    stop = meta["samples"][cue.get("until_frame", meta["frames"])]
    require(start + len(x) > 0 and start < stop, "Sound falls outside the media")
    if "until_frame" in cue:
        require(start + len(x) >= stop - ms(1), f"{key} is too short for the requested sustain")
    left = max(0, start)
    right = min(stop, start + len(x))
    x = x[left - start : right - start]
    pivot = t - left
    require(len(x) > 1 and 0 <= pivot < len(x), "Trim removed the sound anchor")
    # A sustained stereo bed retains width. Short close-mic layers are point sources.
    if kind not in SUSTAINED:
        mono = x.mean(axis=1)
        if rms(mono) < 0.35 * rms(x):
            mono = x[:, int(np.argmax(np.mean(x * x, axis=0)))]
        x = mono[:, None]
    a = ms(18 if kind in SUSTAINED else 2)
    b = ms(38 if kind in SUSTAINED else 9)
    a = min(a, len(x) // 4, pivot)
    b = min(b, len(x) // 4, len(x) - pivot - 1)
    if a:
        x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None] ** 2
    if b:
        x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b))[:, None] ** 2
    family, base, width = KINDS[kind]
    energy = envelope(x, width)
    require(energy.max() > 2e-6, f"Selected take {key} is silent")
    around = bed[max(0, t - ms(120)) : t + ms(120)]
    ambient = 0.0 if rms(around) < 1e-6 else float(np.clip((db(rms(around)) + 27) * 0.36, -4, 3))
    volume = (
        base
        + DISTANCE[cue.get("distance", "mid")]
        + ambient
        + cue.get("trim_db", 0)
        + 12 * (cue.get("strength", 0.65) - 0.65)
        + (impact_db if kind in CONTACTS else 0.0)
    )
    level = min(gain(volume) / energy.max(), gain(min(-3.0, volume + 12)) / np.max(abs(x)))
    p = cue.get("pan", 0)
    z = x * level * np.sqrt(np.array([1.0 - p, 1.0 + p]))
    row.update(
        asset=key,
        family=family,
        start=left,
        end=right,
        anchor_sample=pivot + left,
        level_dbfs=round(float(db(envelope(z, width).max())), 2),
    )
    if kind in CONTACTS:
        # Measure the strongest actual short transient across the entire selection.
        attack = int(np.argmax(envelope(z, 4)))
        row.update(peak_sample=left + attack, error_ms=round(1000 * (attack - pivot) / RATE, 3))
    return row, z


def limit(x, ceiling=-1.5):
    # Short linked lookahead. A final oversampled pass protects reconstructed peaks.
    top = ndimage.maximum_filter1d(np.max(abs(x), axis=1), size=ms(14) + 1)
    att = ndimage.gaussian_filter1d(
        np.minimum(1.0, gain(ceiling) / np.maximum(top, 1.0e-9)), ms(1.3)
    )
    out = x * att[:, None]
    trim = min(1.0, gain(ceiling) / max(true_peak(out), 1.0e-9))
    return out * trim, round(float(-db(att.min() * trim)), 2)


def mix(work, name, impact_db=0, master_db=0):
    root = Path(work)
    dest = root / "renders" / identifier(name)
    number(impact_db, "impact_db", -18, 8)
    number(master_db, "master_db", -20, 16)
    meta, plan, _ = prepare(root, verify=True)
    require(digest(root / "bed.wav") == meta["bed_sha256"], "The original bed changed")
    bed = load_wav(root / "bed.wav")
    require(len(bed) == meta["samples"][-1] and bed.shape[1] == 2, "Bed length or layout changed")
    fx = np.zeros_like(bed)
    bank = {k: load_wav(asset_path(root, k)) for k in plan["assets"]}
    rows = []
    for cue in sorted(plan["events"], key=lambda c: c["frame"]):
        row, z = place(cue, bank, meta, bed, impact_db)
        if z is not None:
            fx[row["start"] : row["end"]] += z
        rows.append(row)
    original = bed * gain(master_db)
    require(true_peak(original) < 1, "Reduce master gain to leave room for the original")
    output, reduction = limit(original + fx * gain(master_db))
    with staging(dest) as d:
        pcm24(d / "mix.wav", output)
        wav(d / "effects.wav", fx * gain(master_db))
        write(d / "plan.json", plan)
        write(d / "routing.json", read(root / "routing.json"))
        result = {
            "source_sha256": meta["sha256"],
            "samples": len(bed),
            "rate": RATE,
            "master_db": master_db,
            "impact_db": impact_db,
            "max_reduction_db": reduction,
            "original": measures(original),
            "enhanced": measures(output),
            "mix_sha256": digest(d / "mix.wav"),
            "effects_sha256": digest(d / "effects.wav"),
            "events": rows,
        }
        write(d / "report.json", result)
    return {
        "render": name,
        "cues": len(rows),
        "levels": result["enhanced"],
        "max_reduction_db": reduction,
    }
