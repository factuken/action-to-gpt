---
name: action-to-gpt-basketball
description: Plan basketball Foley from real ball and player motion. Use for dribbles, gathers, screens, shoe stops, rim rattles, glass, dunks and net movement.
---

# Basketball

Use the assigned span or [inspect the source](../action-to-gpt/references/commands.md). Return [cue decisions](../action-to-gpt/references/cues.md) with separate object IDs for independent ball, shoe and hardware events.

## Trace the possession

- Mark floor contact at the ball's lowest visible point and direction reversal. Confirm which low points are lighting reflections. Group the hand recapture separately if audible. A crossover can increase cadence while shortening the bounce. Stop dribble cues at the gather.
- A pass release can be quiet. A catch compresses palms and brings the ball to rest. Add `gear` for grip or jersey motion at close range. Do not invent a floor bounce between two airborne hands.
- Place shoe squeaks on lateral braking or a pivot with load. Use `step` for takeoff and landing according to the two feet. A stationary player at the perimeter is not another sound layer.
- For a bank, follow glass, rim and net in the visible order. A clean swish needs only `gear` for net drag. A rim-out has a distinct rebound path. A dunk may shake the rim after the hand releases. A player missing the shot can still make a clear ball-to-rim `clean` contact.
- An arena broadcast may already have a loud mic behind the glass. Mark a clear recorded rim sound `covered` before adding any other layer.

## Sound brief

> A basketball on an indoor hardwood floor at court level. Isolated low firm dribbles, two softer low-control bounces, a palm catch. Short natural gym reflections and gaps between examples. No sneaker squeaks, crowd, speech or music.

Generate separate takes for shoes and hoop hardware if needed. Match height changes and ball pressure, then check that no periodic sample continues after the pass or shot.
