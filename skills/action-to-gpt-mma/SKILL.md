---
name: action-to-gpt-mma
description: Analyze mixed martial arts, kickboxing and grappling footage for strike checks, clinches, takedowns, mat pressure and cage interaction. Use when kicks or grappling change the sound of combat.
---

# Mixed martial arts

Use the director's frame ranges or [inspect the source](../action-to-gpt/references/commands.md). Return [timed cues](../action-to-gpt/references/cues.md) for the observed phases. Borrow the [boxing guide](../action-to-gpt-boxing/SKILL.md) for a hands-only passage and keep one owner per contact.

## Follow the change in support

1. Track stance, planted foot, hip rotation and the path of the striking surface. A kick may land on a shin, an arm, the torso or open air. A lifted knee can be a check or a feint.
2. For contact with a forearm or raised shin, use `block` with a compact dry slap. Use `body` for damped torso contact and `glance` for a slide. Treat a completed arc without contact as `miss`. Do not infer a hit from camera shake.
3. At clinch distance, look for grips and pressure. Use short `gear` creases and `step` scuffs. A level change may stop at a defended entry.
4. Anchor a takedown to the first weight-bearing contact with the mat. Separate a hand post from a hip landing only if the frames support both. A rolled landing spreads the energy over time. A sprawl often makes a sliding sound and a softer second settlement.
5. Use cage vibration only when the mesh visibly takes weight. A bounce from the fence and mat pressure are different sources. If the venue has ropes or open mats, follow those materials instead.

For ground work, distinguish posted hands, grip adjustments, short strikes and separations. Preserve taps, referee instructions and reactions in the live track. Never add a vocal reaction or a sound that implies an unseen injury.

## Sound brief

> Ringside recording of a weighted practice dummy settling sideways onto a padded training mat. Brief fabric drag, a broad soft mat slap, a short lower resonance, then stillness. Two different landings with clean gaps. No audience, speech or music.

Review the sequence from feet to floor. If the loudest transient precedes the first planted support, move it to the landing. If a cage rattle continues over the next angle, check that it belongs to the same action.
