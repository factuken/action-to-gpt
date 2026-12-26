# Reference evaluation

## Independent picture pass

Watch the muted source before looking at the plan. Assign the discipline, shot boundaries and visible decisions. Use the original frame indices. Examine approach, compression, deflection and release. Keep ambiguous events ambiguous. Do not use the render's transient peaks to author the answer key.

For `--truth`, make a private JSON object containing `source_sha256` from the indexed video and a complete list of `decisions` for the evaluated clip. Each item has a frame and an array of acceptable kinds. Optionally set `object` to distinguish simultaneous contacts. Here is a decisions array for the worked example.

```json
[
  {"frame":18,"allow":["block"],"object":"lead"},
  {"frame":27,"allow":["miss","uncertain"],"object":"rear"},
  {"frame":39,"allow":["clean","body"],"object":"lead"},
  {"frame":55,"allow":["uncertain","covered"]}
]
```

The automated matcher uses one prediction per decision, within one neighboring frame. Unmatched impacts are false positives, so partial annotations need a separate trimmed session. A miss may carry a quiet air movement. An explicit silent decision is stronger evidence than an omitted row.

## Measurements

| Check | Initial review boundary | Interpretation |
| --- | --- | --- |
| Native picture | Same encoded picture payload, frame count, orientation, dimensions and display timeline on a clean MP4 | A comparison intentionally changes pixels and must retain the timeline. Inspect the wipe visually. |
| Contact time | Strongest brief energy within one local frame or 20 ms, whichever is longer | Inspect the waveform for an earlier attack with a later resonance. Compare against the independent contact frame. |
| Audio drift | At most 10 ms lag in active windows, minimum correlation 0.95 | Compare decoded AAC to the intended master at start, middle and end. Silence makes correlation inconclusive. |
| Audio length | Master matches the video sample count. Allow up to 24 ms of AAC padding for MP4. | A duration match alone cannot prove sync. |
| Level | Aim for reconstructed peak at or below -1 dBTP and review more than 3 dB of limiting | The meter uses 4× interpolation. This is an estimate, not a certified loudness meter. |
| Shared audio | Investigate changes over 0.5 dB between cues | Review commentary and ambience separately. If effects span every sample, use ear checks or a known dialogue region. |

All thresholds are starting points for editorial review. Document an approved exception. Do not move a good attack merely to satisfy a peak detector.

## Blind listening rubric

Score each item from 0 to 2. Use 0 for a distracting error, 1 for a mixed result, and 2 for convincing evidence. Leave an unobserved item blank. Keep listener notes and the A/B key separate.

1. **Physical cause.** A catch, miss, block, bounce, or release sounds like what happened.
2. **Timing.** The attack follows the gesture and the tail ends in the correct space.
3. **Force and variation.** A lighter touch differs in tone and weight from a loaded one. No obvious repeated sample or exaggerated bass.
4. **Perspective.** Distance, stereo motion and the room agree with the microphone through cuts.
5. **Preservation.** Words, whistles, crowd and quiet passages stay intelligible.

A critical false positive or any zero warrants revision. Report the five scores and observations separately. A loud favorite does not automatically win. Repeat only the failed check and affected neighboring moments after a narrow change.
