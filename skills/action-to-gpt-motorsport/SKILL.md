---
name: action-to-gpt-motorsport
description: Map racing cars, motorcycles and trackside passes to sustained motor, throttle, tire, curb and surface sounds. Use for onboard, trackside and replay shots.
---

# Motorsport

Use the director's range or [inspect the footage](../action-to-gpt/references/commands.md). Return [cues](../action-to-gpt/references/cues.md) with a separate identity per vehicle. Begin with the uninterrupted sound in the source. Keep a convincing authentic powertrain intact.

## Establish the listening position

- Onboard recording stays with the vehicle. Cabin, helmet and chassis transmission damp different bands. Trackside recording may have a pitch change at closest approach. Do not add a trackside pass to an onboard view.
- Follow visible and audible throttle, braking, pitch drops, changes of gear, wheelspin, load and tire slip. A camera pan alone says little about RPM. Never invent a specific gear or cylinder count. Electric drive, combustion and coasting need different layers.
- Use a continuous `engine` take with `until_frame` for the observed maneuver. Request the entire pitch trajectory in one take when possible. Constant `rate` changes pitch and duration together. Do not simulate a gear change with a gap in the ambience.
- Add road texture with `rolling`. On a curb, sound only the wheels that reach it. Add a short gravel scatter, suspension compression or surface change when visible. A locked tire may squeal. An ordinary turn may stay quiet.
- Keep radio and commentary legible. If adding another vehicle, use its own distance, pan and pass point. Let the receding sound die naturally when the camera cuts and the mic remains trackside.

## Sound brief

> Fixed microphone near the edge of a dry circuit. One racing vehicle approaches from the left under rising load, crosses the mic at the specified time, then recedes to the right. Tire hiss follows the pass and falls away. Continuous neutral air, no commentary, crowd, music or additional vehicles.

Replace the timing and propulsion type with observed details. Align the selected pass anchor to closest approach. Check for duplicate engine tones, hard loop seams, and pitch bends unsupported by the recording.
