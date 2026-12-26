---
name: action-to-gpt-skateboarding
description: Build skateboard sound cues from wheel motion, surface seams, board pop, slides, grinds, catches and landings. Use for street, park and ramp clips.
---

# Skateboarding

Use the director's span or [index the clip](../action-to-gpt/references/commands.md). Return [timed cues](../action-to-gpt/references/cues.md). Track the deck, rider and rolling surface separately.

1. Match the wheel bed to the ground. Smooth concrete, rough asphalt, plywood and tile have different textures. Keep `rolling` active only while wheels carry weight. Place seam ticks where wheels actually cross. If both trucks are visible, use their spacing and speed to time the pair.
2. A tail pop is a short `clean` wood-to-ground attack. A flick is a lighter grip-tape brush. Pumping a ramp does not imply a pop. Cut rolling sound while airborne, leaving only plausible clothing, grip contact and air.
3. For a grind, inspect whether metal trucks touch the obstacle. A boardslide bears on wood. Separate the initial catch, sustained scrape and release. A missed rail can lead to an independent deck landing.
4. A foot catch above ground is a soft `gear` contact. For a landing, distinguish two trucks in sequence from a flat simultaneous landing. Follow the rolling exit. On a bail, track feet and board independently and assign distinct object IDs.

For sustained motion, request enough audio to cover the visible contact without a repeated loop. Use `until_frame` at the actual release and a separate texture when the surface changes.

## Sound brief

> Small hard urethane wheels rolling over coarse paving at board height. Wheels speed up slightly, travel over two uneven seams, then lift cleanly into silence. Dry, detailed location sound with no heel steps, music or voices.

Request isolated pop, slide or landing takes separately. Listen for wheels in the air or a landing before wheel contact. Both are high-priority corrections.
