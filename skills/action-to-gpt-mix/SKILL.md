---
name: action-to-gpt-mix
description: Turn a verified action cue sheet into isolated GPT Sound effects and a synchronized, dialogue-preserving mix. Use for asset preparation, frame alignment, level revisions and clean video or WAV delivery.
---

# Foley Mix

Work from the [director's session](../action-to-gpt/references/commands.md) and [cue definitions](../action-to-gpt/references/cues.md). If no session exists, start with the director. For a request to change only one layer, preserve the approved audio, timing and decisions everywhere else.

## Materialize only the missing sounds

Run `prepare`. Read the small request list and follow [Sound handoff](references/sound.md). Use the available Sound skill for new effects. The Python commands do local analysis, mixing and validation. They have no Sound credentials or network client.

Prefer isolated families of sounds specific to the shot. One take containing distinct gestures can serve several events. Save its original WAV and matching continuation data privately. Never use a second edited broadcast as an “original” bed. A reused approved effect can be staged as a local asset.

## Align and balance

1. Inspect takes with `peaks`. Choose an isolated gesture, set `start_ms`, `anchor_ms` and `end_ms` on each event and compare the attack with the visible contact. Candidate peaks can be resonances. Keep the attack slightly after contact when distance warrants it.
2. Choose strength from approach speed, visible deformation and the response. Do not derive it from commentary level. Vary nearby takes. Avoid stacking a second full strike for glove rebound or a camera-angle change.
3. Add support sounds at lower levels. Use the actual room if present. Preserve commentary, crowd, bell and the pauses between gestures. Silence during a missed punch can be the correct result.
4. Render `mix WORK first`. Inspect `report.json`, the effects-only track, the full mix, and a mono fold-down when playback is possible. For a request for slightly softer hits try `mix WORK softer --impact-db -2`. That trim affects direct, body, block and glancing contacts. It leaves air, footsteps, speech and ambience settings intact. Limiter behavior may change on the loudest peaks.
5. If the user requests a level change across both comparison passes, apply the same `--master-db` before the mix. Keep headroom in the reference. Revisit the mix when the limiter is doing most of the balancing.

Use `export WORK NAME` for the clean MP4. It copies the picture stream. For a requested comparison, pass the same render to [Sound Comparison](../action-to-gpt-comparison/SKILL.md). Ask [Sound Evals](../action-to-gpt-evals/SKILL.md) to check the selected deliverable. Send only requested final media and material limitations.
