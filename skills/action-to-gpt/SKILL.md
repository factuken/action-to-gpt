---
name: action-to-gpt
description: Enhance sound for a supplied video using visible action, the original recording and GPT Sound. Use for realistic sports audio, Foley, silent footage, a revised effects mix, or a requested original-versus-enhanced comparison. Route each scene to the relevant specialist.
---

# Action to GPT

Return a synchronized soundtrack for the supplied picture. Default to a clean video with the same framing, frame order, timing, color, and intelligible production sound. Honor requests for audio alone, a sound plan, or a comparison. Use the user's language for the conversation.

## Inspect the actual source

1. Resolve the video the user supplied. A replacement file takes priority over an earlier cut. Keep the source read-only. Choose a fresh work folder outside the skill package. Never send the video or its soundtrack to a service just to obtain effects.
2. Follow [local commands](references/commands.md) to index the file. Check its audio tracks and timing. If the user needs the original, distinguish the broadcast, an exported edit, and a previous enhancement. A caption such as “Original Sound” proves nothing about the track.
3. Look at the overview. Listen to the source where supported. Identify cuts, replays, masking speech, music already present, quiet sections and changes in microphone distance. For an audio-only request, preserve embedded labels and transitions.
4. Use a few bounded sheets to inspect promising intervals. For a requested frame-by-frame pass, cover every frame, including approach and recoil. Crop review sheets around the action as needed. Read timestamps from the decoded timeline. A camera cut is a new observation, never evidence of an impact.

## Select the specialist per span

Translate observations to the English tags in [routes.json](references/routes.json). Write consecutive, half-open frame ranges in the session's observations.json. Use the router. Open the SKILL.md of each selected sibling and follow its instructions on that range. This is a handoff within the current task. No separate agent, account or API key is needed.

| Visible mechanics | Specialist |
| --- | --- |
| Punches, guard, ring footwork | [Boxing](../action-to-gpt-boxing/SKILL.md) |
| Kicks, grappling, takedowns, cage | [MMA](../action-to-gpt-mma/SKILL.md) |
| Boots, touches, turf and goal | [Soccer](../action-to-gpt-soccer/SKILL.md) |
| Dribbles, hoop, backboard | [Basketball](../action-to-gpt-basketball/SKILL.md) |
| Racket, ball, net and court | [Tennis](../action-to-gpt-tennis/SKILL.md) |
| Deck, trucks, wheels and landings | [Skateboarding](../action-to-gpt-skateboarding/SKILL.md) |
| Vehicle passes, shifting and tires | [Motorsport](../action-to-gpt-motorsport/SKILL.md) |
| Other or ambiguous action, including household and workshop sounds | [Foley](../action-to-gpt-foley/SKILL.md) |

If a montage changes sports, split at the boundary. If several sources share a shot, use one lead specialist and borrow only the relevant detail from another. Assign each physical event once. Use the generalist for incidental objects, ambience, or unresolved evidence. Do not read all specialists for a single shot.

## Build and finish

- Merge specialist observations into one [cue sheet](references/cues.md). Keep decisions for misses, obscured action and sounds already clear in the recording. Describe the visible evidence for each. Treat force as a listening judgment, never a measured physical quantity.
- For a plan-only task, stop with the cue sheet and pending requests. Otherwise follow [Foley Mix](../action-to-gpt-mix/SKILL.md), using GPT Sound for missing effects. For edits to a previous mix, reuse approved takes and change only the requested layer.
- Use [Sound Comparison](../action-to-gpt-comparison/SKILL.md) only when requested. For an audio-only job, skip all graphics.
- Follow the delivery checks in [Sound Evals](../action-to-gpt-evals/SKILL.md). A clip with no playback review has a remaining listening check. Report verified facts, the delivered path, and any material uncertainty. Do not expose working assets or private state.

Keep the session compact. Use summaries, numbered thumbnails, and small result files. Keep media bytes, base64, full logs, prompts containing personal data, raw frame tables, and task IDs out of chat.
