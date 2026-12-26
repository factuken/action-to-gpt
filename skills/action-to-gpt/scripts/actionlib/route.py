"""Use action evidence attached to time ranges, never filenames, transcript or OCR."""

from pathlib import Path

from .common import SKILL, SUITE, fields, integer, read, require, session, write

PROFILES = read(SKILL / "references" / "routes.json")
ALL = set(PROFILES) | {"foley"}
CUES = {tag for p in PROFILES.values() for tags in p.values() for tag in tags}


def choose(evidence, discipline=None):
    require(
        isinstance(evidence, list) and all(isinstance(x, str) for x in evidence),
        "Evidence must be a list of tags",
    )
    tags = set(evidence)
    if discipline is not None:
        require(isinstance(discipline, str) and discipline in ALL, "Unknown discipline")
        return discipline, "explicit"
    scores = {}
    for key, p in PROFILES.items():
        strong = len(tags.intersection(p["strong"]))
        support = len(tags.intersection(p["support"]))
        scores[key] = (3 * strong + min(support, 4), strong)
    # Kicks and grappling change the mechanics even when conventional punches are present.
    if scores["mma"][1] and not any(scores[k][1] for k in ALL - {"mma", "boxing", "foley"}):
        return "mma", "mixed-combat"
    rank = sorted(scores, key=lambda k: (scores[k][1] > 0, scores[k]), reverse=True)
    win, runner = rank[:2]
    if scores[win][0] < 3:
        return "foley", "insufficient"
    if scores[win] == scores[runner] or (scores[runner][1] and scores[win][1]):
        return "foley", "ambiguous"
    return win, "evidence"


def routes(rows, frames):
    require(isinstance(rows, list) and rows, "Supply a list of observations")
    cursor, result = 0, []
    for row in rows:
        fields(row, "start end evidence note discipline", "observation")
        integer(row.get("start"), "scene start", 0, frames - 1)
        require(row["start"] == cursor, "Scenes must be ordered and contiguous")
        end = integer(row.get("end"), "scene end", cursor + 1, frames)
        note = row.get("note")
        require(isinstance(note, str) and note.strip(), "Add a visible observation to each scene")
        sport, why = choose(row.get("evidence"), row.get("discipline"))
        skill = f"action-to-gpt-{sport}"
        require((SUITE / skill / "SKILL.md").is_file(), f"Missing specialist: {skill}")
        result.append(
            {
                **row,
                "skill": skill,
                "reason": why,
                "unknown_tags": sorted(set(row["evidence"]) - CUES),
            }
        )
        cursor = end
    require(cursor == frames, "Include the entire timeline, including quiet scenes")
    return result


def route(work):
    root = Path(work)
    meta = session(root)
    out = routes(read(root / "observations.json"), meta["frames"])
    require(
        not (root / "routing.json").exists() and not (root / "plan.json").exists(),
        "Routing already exists. Use a new session to reroute.",
    )
    write(root / "routing.json", out)
    write(
        root / "plan.json",
        {"version": 1, "source_sha256": meta["sha256"], "assets": {}, "events": []},
    )
    return {
        "scenes": len(out),
        "skills": list(dict.fromkeys(r["skill"] for r in out)),
        "review": [
            i
            for i, r in enumerate(out)
            if r["unknown_tags"] or r["reason"] in ("ambiguous", "insufficient")
        ][:12],
    }
