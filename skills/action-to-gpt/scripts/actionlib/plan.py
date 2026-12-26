"""A portable cue sheet shared by analysis, Sound, playback and evaluation."""

from __future__ import annotations

from pathlib import Path

from .common import RATE, fields, identifier, integer, number, read, require, session
from .route import routes

# Family, target dBFS relative to a nominal -27 dBFS bed, short RMS window (ms).
KINDS = {
    "clean": ("impact", -20, 52),
    "body": ("impact", -23, 64),
    "block": ("block", -24, 49),
    "glance": ("brush", -28, 52),
    "miss": ("air", -34, 77),
    "air": ("air", -35, 82),
    "step": ("steps", -32, 82),
    "gear": ("texture", -35, 108),
    "effort": ("breath", -37, 145),
    "rolling": ("rolling", -33, 180),
    "engine": ("engine", -27, 220),
    "bed": ("ambience", -38, 350),
    "uncertain": (None, None, None),
    "covered": (None, None, None),
}
CONTACTS = {"clean", "body", "block", "glance"}
SUSTAINED = {"rolling", "engine", "bed"}
FAMILIES = {v[0] for v in KINDS.values()} - {None}
DISTANCE = {"near": 1.5, "mid": 0, "far": -5.0}


def asset_path(work, name):
    asset_folder = Path(work) / "assets"
    require(not asset_folder.is_symlink(), "Use a real session assets folder")
    path = asset_folder / (identifier(name) + ".wav")
    require(not path.is_symlink(), "Copy the selected WAV into the session")
    return path


def check_asset(key, item):
    identifier(key)
    fields(item, "family origin prompt seconds", "asset")
    require(item.get("family") in FAMILIES, f"Unknown family for {key}")
    require(item.get("origin") in ("local", "sound"), f"Set origin for {key}")
    if item["origin"] == "sound":
        require(
            isinstance(item.get("prompt"), str) and item["prompt"].strip(),
            f"Describe the isolated sound for {key}",
        )
        seconds = number(item.get("seconds"), "seconds", 0.1, 180)
        require(abs(10 * seconds - round(10 * seconds)) < 1e-7, "Use tenths of a second")
    else:
        require(
            "prompt" not in item and "seconds" not in item, f"Local asset {key} needs no generation"
        )


def check_event(cue, assets, timeline, draft=False):
    fields(
        cue,
        "id frame note kind asset start_ms anchor_ms end_ms until_frame offset_ms "
        "strength distance pan rate trim_db object",
        "event",
    )
    key = identifier(cue.get("id"))
    frame = integer(cue.get("frame"), f"{key}.frame", 0, timeline["frames"] - 1)
    note = cue.get("note")
    require(isinstance(note, str) and note.strip(), f"Describe the visible evidence for {key}")
    kind = cue.get("kind")
    require(kind in KINDS, f"Unknown kind for {key}")
    if "object" in cue:
        identifier(cue["object"])
    family = KINDS[kind][0]
    if not family or (kind == "miss" and "asset" not in cue):
        require(set(cue) <= {"id", "frame", "note", "kind", "object"}, f"{key} must stay silent")
        return
    name = identifier(cue.get("asset"))
    require(
        name in assets and assets[name]["family"] == family,
        f"{key} requires a {family} asset. Check the contact description.",
    )
    require(cue.get("distance", "mid") in DISTANCE, "Unknown microphone distance")
    number(cue.get("strength", 0.65), "strength", 0, 1)
    number(cue.get("pan", 0), "pan", -1, 1)
    number(cue.get("rate", 1), "rate", 0.65, 1.45)
    number(cue.get("trim_db", 0), "trim_db", -24, 8)
    start = number(cue.get("start_ms", 0), "start_ms", 0, 1e8)
    anchor = cue.get("anchor_ms")
    if anchor is None:
        require(draft and "anchor_ms" in cue, f"Set {key}.anchor_ms after inspecting the take")
        anchor = start
    else:
        number(anchor, f"{key}.anchor_ms", start, 1e8)
    if "end_ms" in cue:
        end = number(cue["end_ms"], "end_ms", 0, 1e8)
        require(end > anchor, f"{key} ends before the selected anchor")
    if "until_frame" in cue:
        require(kind in SUSTAINED, "until_frame is for an engine, rolling sound or ambience")
        integer(cue["until_frame"], f"{key}.until_frame", frame + 1, timeline["frames"])
    samples = timeline["samples"]
    span = (samples[frame + 1] - samples[frame]) * 1000 / RATE
    offset = number(cue.get("offset_ms", 0), "offset_ms", -span / 2, span / 2)
    require(
        0 <= samples[frame] + round(offset * RATE / 1000) < samples[-1], "Cue outside the video"
    )


def validate(plan, timeline, draft=False):
    fields(plan, "version source_sha256 assets events", "plan")
    require(
        plan.get("version") == 1 and plan.get("source_sha256") == timeline["sha256"],
        "This plan belongs to a different source or version",
    )
    assets, events = plan.get("assets"), plan.get("events")
    require(
        isinstance(assets, dict) and isinstance(events, list) and events,
        "Add observations to the cue sheet",
    )
    for key, item in assets.items():
        check_asset(key, item)
    ids, seen, used = set(), set(), set()
    for event in events:
        check_event(event, assets, timeline, draft=draft)
        require(event["id"] not in ids, "Duplicate event ID")
        ids.add(event["id"])
        if event["kind"] in CONTACTS | {"miss", "uncertain", "covered"}:
            k = event["frame"], event.get("object", "subject")
            require(
                k not in seen,
                "Conflicting physical decisions. Name distinct objects if simultaneous.",
            )
            seen.add(k)
        if "asset" in event:
            used.add(event["asset"])
    require(used == set(assets), "Omit unused assets. Only request sounds with an audible cue.")


def prepare(work, verify=False):
    root = Path(work)
    timeline = session(root, verify=verify)
    selected = read(root / "routing.json")
    require(
        selected == routes(read(root / "observations.json"), timeline["frames"]),
        "Scene observations changed. Rebuild routing in a fresh work folder.",
    )
    plan = read(root / "plan.json")
    validate(plan, timeline, draft=not verify)
    draft, local, saved, partial = {}, [], [], []
    for name, a in plan["assets"].items():
        p = asset_path(root, name)
        state = p.with_suffix(".dat")
        if p.is_file() and p.stat().st_size > 0:
            saved.append(name)
        elif p.exists() or state.exists():
            partial.append(name)
        elif a["origin"] == "sound":
            draft[name] = {"seconds": a["seconds"], "caption": {"description": a["prompt"]}}
        else:
            local.append(name)
    summary = {
        "events": len(plan["events"]),
        "unmarked": [
            cue["id"] for cue in plan["events"] if "asset" in cue and cue.get("anchor_ms") is None
        ],
        "staged": saved,
        "missing_local": local,
        "partial": partial,
        "requests": draft,
        "missing_continuation": [
            k
            for k in saved
            if plan["assets"][k]["origin"] == "sound"
            and not asset_path(root, k).with_suffix(".dat").is_file()
        ],
    }
    if verify:
        require(
            not (local or partial or draft), "Resolve the missing audio in prepare before rendering"
        )
    return timeline, plan, summary
