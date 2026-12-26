"""Copy the picture on a normal export. Check the result before releasing it."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import numpy as np

from .common import (
    FF,
    RATE,
    digest,
    identifier,
    read,
    require,
    run,
    session,
    staging,
    video_info,
)


def inputs(work, name):
    root = Path(work)
    meta = session(root, verify=True)
    folder = root / "renders" / identifier(name)
    report = read(folder / "report.json")
    require(report["source_sha256"] == meta["sha256"], "Render belongs to another source")
    for path, key in [("mix.wav", "mix_sha256"), ("effects.wav", "effects_sha256")]:
        require(digest(folder / path) == report[key], f"{path} changed since the mix")
    require(digest(root / "bed.wav") == meta["bed_sha256"], "Base audio changed")
    return meta, folder, report


def payload(path, index):
    return run(
        [
            *FF,
            "-i",
            path,
            "-map",
            f"0:{index}",
            "-c:v",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        ]
    )


def mux(video, meta, track, dest, copy_picture=True):
    v = meta["video"]
    origin = meta["pts"][0] * Fraction(v["time_base"])
    offset = ["-copyts", "-itsoffset", f"{-float(origin):.10f}"] if origin else []
    args = [
        *FF,
        "-n",
        *offset,
        "-i",
        video,
        "-i",
        track,
        "-map",
        f"0:{v['index']}",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-ar",
        RATE,
        "-b:a",
        "288k",
        "-avoid_negative_ts",
        "disabled",
        "-video_track_timescale",
        Fraction(v["time_base"]).denominator,
        "-movie_timescale",
        240000,
        "-movflags",
        "+faststart",
        dest,
    ]
    run(args)
    result = check_video(dest, meta)
    if copy_picture:
        require(payload(video, v["index"]) == payload(dest, 0), "Video stream changed during mux")
        result["matching_video_payload"] = True
    return result


def check_video(path, ref):
    """Also decode the result to catch corrupt or incomplete streams."""
    meta = video_info(path)
    require(len(meta["audio"]) == 1, "Expected one audio mix")
    require(meta["frames"] == ref["frames"], "Frame count changed")
    require(
        (meta["video"]["width"], meta["video"]["height"], meta["rotation"])
        == (ref["video"]["width"], ref["video"]["height"], ref["rotation"]),
        "Picture geometry changed",
    )
    delta = int(np.max(np.abs(np.subtract(meta["samples"], ref["samples"]))))
    require(delta <= 2, "Picture timeline changed")
    track = meta["audio"][0]
    require(track.get("duration_ts") is not None, "Missing encoded audio duration")
    tb = Fraction(track["time_base"])
    audio_len = float(track["duration_ts"] * tb)
    off = float(
        track.get("start_pts", 0) * tb - meta["pts"][0] * Fraction(meta["video"]["time_base"])
    )
    require(
        abs(audio_len - ref["duration"]) <= 0.024 and abs(off) < 0.002, "Soundtrack timing changed"
    )
    run([*FF, "-i", path, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"])
    return {
        "frames": meta["frames"],
        "max_picture_delta_samples": delta,
        "audio_offset_ms": round(off * 1000, 4),
    }


def export(work, name):
    meta, folder, _ = inputs(work, name)
    with staging(folder / "delivery") as d:
        result = mux(meta["source"], meta, folder / "mix.wav", d / "enhanced.mp4")
    return {**result, "output": str(folder / "delivery" / "enhanced.mp4")}
