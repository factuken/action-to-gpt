"""Local file and media primitives shared by the skills."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path

RATE = 48000
SKILL = Path(__file__).resolve().parents[2]
SUITE = SKILL.parent
FF = ["ffmpeg", "-nostdin", "-v", "error", "-xerror"]


class Invalid(ValueError):
    """A user-correctable input or verification error."""


def require(ok, message):
    if not ok:
        raise Invalid(message)


def number(value, name, lo, hi):
    require(
        type(value) in (float, int) and math.isfinite(value) and lo <= value <= hi,
        f"{name} must be between {lo} and {hi}",
    )
    return value


def integer(value, name, lo, hi):
    require(type(value) is int, f"{name} must be an integer")
    return number(value, name, lo, hi)


def identifier(value):
    require(
        isinstance(value, str) and re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", value),
        "Use lowercase letters, digits, hyphens or underscores in IDs",
    )
    return value


def fields(obj, allowed, name):
    require(isinstance(obj, dict), f"{name} must be an object")
    extra = obj.keys() - set(allowed.split())
    require(not extra, f"Unexpected {name} fields: {', '.join(sorted(extra))}")


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"Duplicate JSON key {key} in {Path(path).name}")
            result[key] = value
        return result

    def invalid_number(value):
        raise Invalid(f"Invalid JSON constant {value}")

    return json.loads(
        Path(path).read_text(encoding="utf-8"),
        object_pairs_hook=unique,
        parse_constant=invalid_number,
    )


def write(path, value):
    with Path(path).open("x", encoding="utf-8") as out:
        json.dump(value, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


@contextmanager
def staging(destination):
    """Only our temporary directory can be removed on failure."""
    dst = Path(destination).absolute()
    require(not os.path.lexists(dst), f"Choose a fresh path. Already exists: {dst.name}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix=".action-", dir=dst.parent))
    try:
        yield scratch
        require(not os.path.lexists(dst), f"Output already exists: {dst.name}")
        scratch.rename(dst)
    finally:
        if scratch.exists():
            shutil.rmtree(scratch)


def run(cmd):
    p = subprocess.run([str(x) for x in cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        detail = p.stderr.decode("utf-8", "replace").strip()[-450:]
        raise Invalid(f"{cmd[0]} failed ({p.returncode}): {detail}")
    return p.stdout


def ffprobe(path, *args):
    return json.loads(run(["ffprobe", "-v", "error", *args, "-of", "json", Path(path).resolve()]))


def video_info(source):
    """Return presentation timestamps of decoded frames, including VFR and B frames."""
    data = ffprobe(
        source,
        "-show_streams",
        "-show_format",
        "-show_entries",
        "stream=index,codec_type,codec_name,time_base,width,height,start_pts,duration_ts,"
        "channels,sample_rate,avg_frame_rate,color_transfer,color_space,color_range,pix_fmt,sample_aspect_ratio:"
        "stream_disposition=attached_pic:stream_tags=language:stream_side_data=rotation:"
        "format=duration,format_name",
    )
    tracks = data["streams"]
    video = next(
        (
            s
            for s in tracks
            if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    require(video is not None, "No playable video stream")
    index = video["index"]
    rows = ffprobe(
        source,
        "-select_streams",
        str(index),
        "-show_frames",
        "-show_entries",
        "frame=best_effort_timestamp,duration,pkt_duration",
    )["frames"]
    require(rows and all("best_effort_timestamp" in r for r in rows), "Missing frame timestamps")
    pts = [int(r["best_effort_timestamp"]) for r in rows]
    require(
        all(b > a for a, b in zip(pts, pts[1:])),
        "Video needs strictly increasing presentation times",
    )
    tb = Fraction(video["time_base"])
    last = int(rows[-1].get("duration") or rows[-1].get("pkt_duration") or 0)
    end = int(video.get("start_pts", pts[0])) + int(video.get("duration_ts", 0))
    if end <= pts[-1]:
        end = pts[-1] + (last or (pts[-1] - pts[-2] if len(pts) > 1 else 0))
    require(end > pts[-1], "Cannot establish the end of the last frame")
    frames = [round((p - pts[0]) * tb * RATE) for p in pts + [end]]
    require(all(b > a for a, b in zip(frames, frames[1:])), "Subsample frame spacing")
    rot = next((int(x["rotation"]) for x in video.get("side_data_list", []) if "rotation" in x), 0)
    sar = video.get("sample_aspect_ratio", "1:1")
    aspect = Fraction(video["width"], video["height"])
    if sar and sar not in ("N/A", "0:1"):
        aspect *= Fraction(sar.replace(":", "/"))
    if rot % 180:
        aspect = 1 / aspect
    return {
        "video": video,
        "rotation": rot,
        "aspect": float(aspect),
        "pts": pts,
        "end_pts": end,
        "samples": frames,
        "frames": len(pts),
        "duration": frames[-1] / RATE,
        "format": data["format"]["format_name"],
        "audio": [s for s in tracks if s["codec_type"] == "audio"],
    }


def session(work, verify=False):
    meta = read(Path(work) / "timeline.json")
    if verify:
        require(digest(meta["source"]) == meta["sha256"], "Source changed. Inspect it again.")
    return meta


def decode(source, meta, track=0):
    """Align audio to the first visible frame, preserving silence before a late track."""
    import numpy as np

    n = meta["samples"][-1]
    if not meta["audio"]:
        require(track == 0, "No audio streams")
        return np.zeros((n, 2), dtype=np.float32)
    integer(track, "audio track", 0, len(meta["audio"]) - 1)
    origin = Fraction(meta["video"]["time_base"]) * meta["pts"][0]
    af = (
        f"asetpts=PTS-({origin.numerator}/{origin.denominator})/TB,"
        f"aresample={RATE}:async=1:first_pts=0,atrim=end_sample={n}"
    )
    raw = run(
        [
            *FF,
            "-copyts",
            "-i",
            Path(source).resolve(),
            "-map",
            f"0:a:{track}",
            "-vn",
            "-af",
            af,
            "-ac",
            "2",
            "-f",
            "f32le",
            "-",
        ]
    )
    samples = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
    require(np.isfinite(samples).all(), "Non-finite audio")
    return np.pad(samples[:n], ((0, max(0, n - len(samples))), (0, 0)))


def wav(path, data):
    import numpy as np
    from scipy.io import wavfile

    require(not os.path.lexists(path), "Output WAV already exists")
    require(np.isfinite(data).all(), "Invalid samples")
    wavfile.write(str(path), RATE, np.asarray(data, dtype=np.float32))


def pcm24(path, data):
    p = subprocess.run(
        [
            *FF,
            "-n",
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-i",
            "-",
            "-c:a",
            "pcm_s24le",
            str(Path(path).resolve()),
        ],
        input=data.astype("<f4").tobytes(),
        stderr=subprocess.PIPE,
    )
    require(p.returncode == 0, p.stderr.decode("utf-8", "replace")[-250:])
