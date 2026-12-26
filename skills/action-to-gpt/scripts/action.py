#!/usr/bin/env python3
"""Action to GPT local commands. All output is bounded text or files in the selected work folder."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from actionlib.common import Invalid, identifier, integer, require, write


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    def command(name, help, work=True):
        p = commands.add_parser(name, help=help)
        if work:
            p.add_argument("work", type=Path)
        return p

    p = command("inspect", "Index a local video and create a compact contact sheet", False)
    p.add_argument("source", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--audio-track", type=int, default=0, help="Zero-based audio stream ordinal")
    p.add_argument("--tiles", type=int, default=12)
    p = command("sheet", "Review a range of decoded frames")
    p.add_argument("start", type=int)
    p.add_argument("end", type=int, help="Exclusive frame index")
    p.add_argument("name")
    p.add_argument("--stride", type=int, default=1)
    p.add_argument("--columns", type=int, default=6)
    p.add_argument("--width", type=int, default=168)
    p.add_argument("--crop", nargs=4, type=float, metavar=("X", "Y", "W", "H"))
    command("route", "Resolve visual observations to specialist skills")
    p = command("prepare", "Validate the plan and save missing Sound requests locally")
    p.add_argument("--name", default="requests", help="New JSON filename stem in the work folder")
    p = command("peaks", "Find candidate anchors in a WAV", False)
    p.add_argument("wav", type=Path)
    p.add_argument("--count", type=int, default=12)
    p = command("mix", "Render a new, named mix from existing assets")
    p.add_argument("name")
    p.add_argument("--impact-db", type=float, default=0)
    p.add_argument("--master-db", type=float, default=0)
    p = command("export", "Mux a mix into an MP4, preserving the video stream")
    p.add_argument("name")
    p = command("compare", "Optional one-pass original-to-enhanced reveal")
    p.add_argument("name")
    p.add_argument(
        "--switch", required=True, type=float, help="Center of the sound transition in seconds"
    )
    p.add_argument("--sweep", default=1.2, type=float, help="Total sweep duration in seconds")
    p.add_argument("--font", help="Optional local TTF or OTF")
    return root


def dispatch(command, **args):
    if command == "route":
        from actionlib.route import route

        return route(**args)
    if command == "prepare":
        from actionlib.plan import prepare

        _, _, report = prepare(args["work"])
        target = args["work"] / (identifier(args["name"]) + ".json")
        require(not target.exists(), "Choose a fresh --name for the request sheet")
        write(target, report)
        return {
            "sheet": str(target),
            **{k: len(v) if k != "events" else v for k, v in report.items()},
        }
    if command == "peaks":
        from actionlib.audio import peaks

        return peaks(args["wav"], integer(args["count"], "count", 1, 32))
    if command in ("inspect", "sheet"):
        from actionlib.inspect_video import inspect, sheet

        return (inspect if command == "inspect" else sheet)(**args)
    if command == "mix":
        from actionlib.audio import mix

        return mix(**args)
    if command == "compare":
        from actionlib.comparison import compare

        return compare(**args)
    if command == "export":
        from actionlib.delivery import export

        return export(**args)
    raise Invalid("Unknown command")


if __name__ == "__main__":
    try:
        print(json.dumps(dispatch(**vars(parser().parse_args())), indent=2, allow_nan=False))
    except (OSError, ValueError, ImportError, KeyError, TypeError, IndexError) as exc:
        print(f"Action to GPT: {str(exc)[:480]}", file=sys.stderr)
        sys.exit(2)
