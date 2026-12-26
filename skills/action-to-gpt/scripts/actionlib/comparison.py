"""Optional single-pass comparison for an ordinary landscape SDR source."""

from __future__ import annotations

import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .audio import gain, load_wav
from .common import FF, RATE, number, pcm24, require, staging, video_info, write
from .delivery import check_video, inputs, mux


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def position(times, switch, sweep):
    # smooth(0.41587...) = 0.375, hence the 80/20 line crosses 50% at switch.
    t = (times - switch) / sweep + (0.5 - np.sin(np.arcsin(0.25) / 3))
    return 0.8 * (1 - smooth(t))


def curve(times, switch, sweep):
    return smooth((0.5 - position(times, switch, sweep) + 0.17) / 0.34)


def matched_audio(a, b, switch, sweep):
    require(a.shape == b.shape, "Both versions must use the same timeline")
    t = np.arange(len(a)) / RATE
    alpha = curve(t, switch, sweep)
    # Linear fades preserve shared commentary. An equal-power fade would boost it.
    return a + (b - a) * alpha[:, None]


class Overlay:
    def __init__(self, width, height, font):
        self.w, self.h, self.font = width, height, font
        self.uv = np.clip(np.rint(128 + 0.82 * (np.arange(256) - 128)), 0, 255).astype("uint8")

    @lru_cache(maxsize=3)
    def label(self, text):
        max_w = self.w * (0.166 if text == "Improved" else 0.50)
        size = max(12, round(self.h * 0.055))
        while True:
            f = (
                ImageFont.truetype(self.font, size * 2)
                if self.font
                else ImageFont.load_default(size=size * 2)
            )
            if f.getlength(text) < max_w * 2 or size <= 8:
                break
            size -= 1
        bb = f.getbbox(text)
        pad = max(5, round(size * 0.4))
        W = 2 * math.ceil((bb[2] - bb[0] + 2 * pad) / 4)
        H = 2 * math.ceil((bb[3] - bb[1] + 2 * pad) / 4)
        im = Image.new("RGBA", (2 * W, 2 * H))
        d = ImageDraw.Draw(im)
        words = text.partition("/")
        d.text((pad - bb[0], pad - bb[1]), words[0], font=f, fill="white")
        if words[1]:
            d.text(
                (pad - bb[0] + f.getlength(words[0]), pad - bb[1]),
                "/" + words[2],
                font=f,
                fill="#aaffe3",
            )
        shadow = Image.new("RGBA", im.size)
        shadow.putalpha(
            im.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
        )
        return Image.alpha_composite(shadow, im).resize((W, H), Image.Resampling.LANCZOS)

    def paint(self, planes, im, x, y, opacity):
        if opacity <= 0:
            return
        w, h = im.size
        left = 2 * round((x - w / 2) / 2)
        top = 2 * round((y - h / 2) / 2)
        if left < 0 or left + w > self.w or top < 0 or top + h > self.h:
            return
        r, g, b, a = np.asarray(im, dtype=float).transpose(2, 0, 1)
        a *= opacity / 255
        luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
        for j, pixels in enumerate(
            (16 + 0.85882 * luma, 128 + 0.47402 * (b - luma), 128 + 0.55794 * (r - luma))
        ):
            scale = 1 if j == 0 else 2
            dest = planes[j][top // scale : (top + h) // scale, left // scale : (left + w) // scale]
            alpha, fg = a, pixels * a
            if j:
                alpha = a.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
                fg = fg.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
            dest[:] = np.rint(dest * (1 - alpha) + fg).clip(0, 255).astype("uint8")

    def draw(self, data, frac):
        w, h = self.w, self.h
        size = w * h
        y = np.frombuffer(data, dtype=np.uint8).copy()
        planes = [
            y[:size].reshape(h, w),
            y[size : size + size // 4].reshape(h // 2, w // 2),
            y[size + size // 4 :].reshape(h // 2, w // 2),
        ]
        col = round(frac * w)
        for c in planes[1:]:
            c[:, : col // 2] = self.uv[c[:, : col // 2]]
        if col:
            half = max(1, w // 900)
            planes[0][:, max(0, col - half) : col + half] = 230
            for c in planes[1:]:
                c[:, max(0, (col - half) // 2) : (col + half + 1) // 2] = 128
        left = float(smooth((frac - 0.35) / 0.25))
        expanded = float(smooth((0.38 - frac) / 0.25))
        self.paint(planes, self.label("Original Sound"), col / 2, h * 0.135, left)
        self.paint(planes, self.label("Improved"), (w + col) / 2, h * 0.135, 1 - expanded)
        self.paint(
            planes, self.label("Improved with /action-to-gpt"), (w + col) / 2, h * 0.135, expanded
        )
        return y.tobytes()


def draw_video(meta, output, switch, sweep, font):
    v = meta["video"]
    w, h = v["width"], v["height"]
    pts = np.diff(meta["samples"])
    require(v.get("avg_frame_rate", "0/0") not in ("0/0", "0/1"), "Unknown frame cadence")
    require(
        max(pts) - min(pts) <= 1,
        "Comparison requires constant cadence. The clean mix supports VFR.",
    )
    require(
        meta["rotation"] == 0
        and w >= 480
        and w >= h
        and w % 2 == h % 2 == 0
        and abs(meta["aspect"] - w / h) < 0.001
        and v.get("pix_fmt") == "yuv420p"
        and v.get("color_space", "bt709") in ("bt709", "unknown")
        and v.get("color_transfer", "bt709") in ("bt709", "unknown", "iec61966-2-1")
        and v.get("color_range", "tv") != "pc",
        "Use landscape square-pixel, unrotated 8-bit SDR BT.709 limited-range yuv420p for comparisons",
    )
    fmt = [
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
    ]
    drawer = Overlay(w, h, font)
    decode = [
        *FF,
        "-i",
        meta["source"],
        "-map",
        f"0:{v['index']}",
        "-an",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "yuv420p",
        "-f",
        "rawvideo",
        "-",
    ]
    encode = [
        *FF,
        "-n",
        "-f",
        "rawvideo",
        *fmt,
        "-s",
        f"{w}x{h}",
        "-framerate",
        v["avg_frame_rate"],
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "fast",
        *fmt,
        "-movie_timescale",
        "240000",
        str(output),
    ]
    with (
        subprocess.Popen(decode, stdout=subprocess.PIPE) as dec,
        subprocess.Popen(encode, stdin=subprocess.PIPE) as enc,
    ):
        try:
            for stamp in meta["samples"][:-1]:
                data = dec.stdout.read(w * h * 3 // 2)
                require(len(data) == w * h * 3 // 2, "Frame decode ended early")
                enc.stdin.write(drawer.draw(data, float(position(stamp / RATE, switch, sweep))))
        finally:
            enc.stdin.close()
            dec.stdout.close()
        require(enc.wait() == 0 and dec.wait() == 0, "Comparison encode failed")


def compare(work, name, switch, sweep=1.2, font=None):
    meta, folder, report = inputs(work, name)
    number(sweep, "sweep", 0.1, meta["duration"])
    number(switch, "switch", 0.416 * sweep, meta["duration"] - 0.585 * sweep)
    src = load_wav(Path(work) / "bed.wav") * gain(report["master_db"])
    enhanced = load_wav(folder / "mix.wav")
    audio = matched_audio(src, enhanced, switch, sweep)
    with staging(folder / "comparison") as d:
        pcm24(d / "comparison.wav", audio)
        temp = d / "picture.mp4"
        draw_video(meta, temp, switch, sweep, font)
        result = mux(
            temp, video_info(temp), d / "comparison.wav", d / "comparison.mp4", copy_picture=False
        )
        check_video(d / "comparison.mp4", meta)
        temp.unlink()
        write(
            d / "settings.json", {"switch": switch, "sweep": sweep, "source_sha256": meta["sha256"]}
        )
    return {**result, "output": str(folder / "comparison" / "comparison.mp4")}
