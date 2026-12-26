# One clock for picture and sound

Use decoded display order, starting at frame zero. The authoritative time is the frame's PTS minus the first displayed PTS. Use the integer 48 kHz boundaries from `timeline.json`. A cue goes on the first credible contact frame, often before maximum deformation. Inspect the approach and at least one frame of follow-through. For objects crossing in projection, require corroboration such as compression, rebound, deflection, rotation, or a corresponding recorded sound.

## Plan

`route` creates `plan.json` with a version, source fingerprint, assets and events. Preserve version and fingerprint. Edit the two collections. [The worked example](../../../examples/boxing.json) shows the fields without a video-specific header.

An asset ID names `assets/ID.wav` within the private session. Use lowercase letters, digits, hyphens and underscores. No paths or URLs are accepted as IDs. Each Sound asset has `origin` set to `sound`, a `family`, a detailed `prompt`, and `seconds` in tenths. A local asset only needs `origin` set to `local` and `family`. Reuse one file by selecting different isolated gestures from it.

| Decision in `kind` | Asset family | Intended sound |
| --- | --- | --- |
| clean | impact | Direct transfer of energy |
| body | impact | Damped contact, clothing or padding |
| block | block | Energy absorbed by a guard or obstacle |
| glance | brush | Tangential or sliding contact |
| miss | air or no asset | Passing air only if the mic could hear it |
| uncertain, covered | No asset | Preserve an unresolved or already audible event |
| air | air | Approach, separation, fast return |
| step | steps | Shoe, foot or other planted support |
| gear | texture | Objects, fabric, net, ropes, loose parts |
| effort | breath | Short, nonverbal exertion |
| rolling | rolling | Wheel surface or sustained slide |
| engine | engine | A matched engine or motor pass |
| bed | ambience | Fill a genuine ambience gap |

Every event needs a unique `id`, a valid `frame`, `kind`, and `note` describing the evidence. For simultaneous independent contacts use distinct `object` IDs. An object and frame can have only one physical decision. A separate movement layer can share that frame. Never stack several full-volume hits to simulate one contact.

Every audible event also needs `asset` and `anchor_ms`. While a take is still missing, use `"anchor_ms": null`. The request step lists these events as `unmarked`. The mixer needs an actual number. Mark the attack in the original WAV. Times in the WAV are absolute milliseconds even after trimming. Use the asset's first clear attack or a meaningful movement landmark. The asset anchor is aligned to the video sample at the marked frame. A gentle sound starting at time zero can use 0. Supply a short silent lead-in before a sharp attack when available.

- Optional `start_ms` and `end_ms` isolate one gesture. The default is the whole file. Leave enough of the natural tail. Check the selected region for additional hits.
- Use `offset_ms` for subframe adjustment up to half the local frame length. Negative values are allowed. For a longer approach, place an air cue on an earlier visible motion instead of moving the impact.
- `strength` ranges from 0 to 1. The default is 0.65. A 0.25 increase moves the energy target by 3 dB before peak protection. Use a silent decision to omit an effect. `trim_db` ranges from -24 to +8 for an individual balance change.
- `distance` is `near`, `mid` (default) or `far`, relative to the microphone. Keep the same perspective across cuts when the recorded perspective stays constant.
- `pan` is -1 for left through 1 for right. Default 0. Use small offsets unless a moving source clearly crosses the microphone. `rate` is playback speed from 0.65 to 1.45, default 1. Changing it also shifts pitch.
- `until_frame` ends a rolling, engine or ambience layer at an exclusive frame boundary. The trimmed take must cover the requested span at the selected rate. Do not loop a clearly identifiable sound.

## Handoff

For each scene record the source frames, observable sequence, assigned specialist, audible decision and uncertainty. An event with no audible evidence can stay silent. The mix skill stages the WAVs, sets anchor positions and revisits questionable cuts. Evaluation uses independent picture annotations when available.
