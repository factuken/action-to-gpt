"""Make small visual decision aids. Nothing in this module infers a sport."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import (
    FF,
    RATE,
    decode,
    digest,
    integer,
    require,
    run,
    session,
    staging,
    video_info,
    wav,
    write,
)


def sheets(meta, indices, folder, columns, width, crop=None):
    require(indices, "Empty frame range")
    integer(width, "tile width", 64, 640)
    integer(columns, "columns", 1, 8)
    frame_aspect = meta["aspect"]
    filters = []
    if crop:
        x, y, w, h = crop
        require(
            0 <= x and 0 <= y and 0 < w and 0 < h and x + w <= 1.000001 and y + h <= 1.000001,
            "Crop must fit inside the displayed picture",
        )
        filters.append(f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y}")
        frame_aspect *= w / h
    height = round(width / frame_aspect)
    require(40 <= height <= 960, "Use a different tile size or crop")
    cols = min(columns, len(indices), max(1, 2304 // width))
    per_page = min(48, max(1, 1800 // (height + 18)) * cols)
    font = ImageFont.load_default(size=12)
    pages = []
    for s in range(0, len(indices), per_page):
        group = indices[s : s + per_page]
        select = "select=" + "+".join(f"eq(n\\,{i})" for i in group)
        vf = ",".join([select, *filters, f"scale={width}:{height}:flags=area"])
        data = run(
            [
                *FF,
                "-i",
                meta["source"],
                "-map",
                f"0:{meta['video']['index']}",
                "-an",
                "-vf",
                vf,
                "-fps_mode",
                "passthrough",
                "-frames:v",
                len(group),
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        size = width * height * 3
        require(len(data) == size * len(group), "Frame sheet decode did not match the timeline")
        page = Image.new(
            "RGB", (cols * width, math.ceil(len(group) / cols) * (height + 18)), "#121419"
        )
        draw = ImageDraw.Draw(page)
        for j, i in enumerate(group):
            px, py = j % cols * width, j // cols * (height + 18)
            page.paste(
                Image.frombytes("RGB", (width, height), data[size * j : size * (j + 1)]), (px, py)
            )
            draw.text(
                (px + 3, py + height + 1),
                f"{i}   {meta['samples'][i] / RATE:.3f}s",
                fill="#ffe6a1",
                font=font,
            )
        name = f"frames-{group[0]:06d}-{group[-1]:06d}.jpg"
        page.save(folder / name, quality=89)
        pages.append(name)
    return pages


def inspect(source, work, audio_track=0, tiles=12):
    from .audio import measures

    source = Path(source).resolve(strict=True)
    require(source.is_file(), "Use a local video file")
    integer(tiles, "overview tiles", 1, 24)
    with staging(work) as out:
        meta = video_info(source)
        meta.update(source=str(source), sha256=digest(source), audio_track=audio_track, rate=RATE)
        track = decode(source, meta, audio_track)
        wav(out / "bed.wav", track)
        meta["bed_sha256"] = digest(out / "bed.wav")
        meta["measures"] = measures(track)
        picks = sorted(set(np.linspace(0, meta["frames"] - 1, tiles).round().astype(int).tolist()))
        pages = sheets(meta, picks, out, 4, 225)
        meta["overview"] = pages
        write(out / "timeline.json", meta)
        (out / "assets").mkdir()
        write(
            out / "observations.json",
            [{"start": 0, "end": meta["frames"], "evidence": [], "note": ""}],
        )
    return {
        "frames": meta["frames"],
        "seconds": round(meta["duration"], 5),
        "overview": pages,
        "audio_tracks": len(meta["audio"]),
        "selected": audio_track if meta["audio"] else None,
        "levels": meta["measures"],
    }


def sheet(work, start, end, name, stride=1, columns=6, width=168, crop=None):
    from .common import identifier

    meta = session(work, verify=True)
    integer(start, "first frame", 0, meta["frames"] - 1)
    integer(end, "exclusive end", start + 1, meta["frames"])
    integer(stride, "stride", 1, meta["frames"])
    indices = list(range(start, end, stride))
    with staging(Path(work) / "sheets" / identifier(name)) as out:
        pages = sheets(meta, indices, out, columns, width, crop)
    return {"pages": len(pages), "frames": len(indices), "first": pages[0], "last": pages[-1]}
