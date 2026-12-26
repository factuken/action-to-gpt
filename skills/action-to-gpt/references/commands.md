# Local workflow

Run from the package root with the environment described in the root README. Resolve paths from the skill directory if the user is working elsewhere. Keep the same workspace through a job. The commands are local and never contact a generator.

```sh
ATG=skills/action-to-gpt/scripts/action.py
W="$(mktemp -d)/session"
python3 "$ATG" inspect "/path/to/input.mp4" "$W"
```

Read the returned overview and the audio track list in `timeline.json`. Track numbers start at zero among audio streams. If needed, start a new session with `--audio-track 1`. A silent source gets a silent bed. The decoder aligns late audio to the first visible frame. Sessions contain private paths and media, so keep them outside the repository.

### Get the decisive frames

```sh
python3 "$ATG" sheet "$W" 30 66 lead-in --stride 3
python3 "$ATG" sheet "$W" 41 53 contact --crop 0.22 0.12 0.56 0.50 --width 210
```

Change example ranges to fit the indexed video. Crop uses normalized x, y, width and height in display orientation. The end frame is exclusive. A stride of one covers every decoded frame. The sheet command writes small pages under `sheets/NAME/`. Keep precise PTS and the sample boundary array in the session, including the exclusive end at `samples[frames]`.

### Route observations

Edit the generated `observations.json` after viewing the pictures. Use the tags in [routes.json](routes.json). For example, this is a 220-frame montage.

```json
[
  {"start":0,"end":135,"evidence":["boxing_gloves","jab","guard","ropes"],"note":"A jab meets the raised glove."},
  {"start":135,"end":220,"evidence":["ball","hoop","backboard"],"note":"A layup banks off the glass."}
]
```

```sh
python3 "$ATG" route "$W"
```

Use the resulting `routing.json` to load the named skills for each section. An explicit `discipline` value such as `"tennis"` is a deliberate user or operator selection. A filename, subtitle, jersey, or scoreboard alone cannot provide it. Unknown tags are listed for review. A named discipline has priority. A grappling or kick sequence takes precedence over generic punching. Conflicting sports and weak cues fall back to Foley. Inspect the evidence before overriding a conflict.

### Prepare assets and a mix

Follow [the cue contract](cues.md) and [Foley Mix](../../action-to-gpt-mix/SKILL.md). The generated plan is editable. Keep its source fingerprint. Each request sheet and named render is immutable, so use fresh names for revisions.

```sh
python3 "$ATG" prepare "$W"
python3 "$ATG" peaks "$W/assets/mitt.wav" --count 6
python3 "$ATG" mix "$W" first
python3 "$ATG" export "$W" first
```

Run `peaks` after the named take exists. `prepare` writes a JSON payload list keyed by asset ID. It never submits anything. The agent handles the Sound calls and saves the returned files. A failed or uncertain submission must be resolved through the Sound skill before sending anything else for that asset. If it cannot be resolved, report the missing layer and keep the plan.

The default clean deliverable is `renders/first/delivery/enhanced.mp4`. For only the soundtrack, use `renders/first/mix.wav` and skip export. The latter is stereo, 48 kHz, 24-bit PCM. A clean MP4 contains the selected video and one mixed audio track. Other language tracks, subtitles, cover art and chapters stay in the source. If the user needs them, plan their mapping separately.

### Resource boundaries

The local mixer holds stereo sample arrays in memory. For long material use the requested time range or work in bounded chunks with pre-roll and natural tails, then assemble against the original presentation timestamps. Do not silently shorten a requested full-length job. If FFmpeg cannot stream-copy the video to MP4 or preserve its timestamps, keep the WAV and explain the container issue before changing the picture.
