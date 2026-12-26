# Action to GPT

[![Hear every move. Action to GPT preview with timed cues for a sleeve rustling, a glove touching a chest and a boot pushing off.](examples/action-to-gpt.gif)](examples/openai-glove-to-heart.mp4)

[**Watch the clip with sound** (2.6 s, MP4)](examples/openai-glove-to-heart.mp4) · Original footage and audio from [OpenAI’s “Reasoning meets sound” on X](https://x.com/OpenAI/status/2135793133971792120).

**Sound design for a video you already have.** Give Codex a clip and ask for realistic sound. The director inspects the picture and the existing recording, calls the relevant specialists, and builds a timed mix with GPT Sound. Dialogue and audience reactions stay anchored to the original picture.

> Use $action-to-gpt on the attached clip. Treat the blocked jab, the missed hook and the clean counter differently. Keep the original commentary, timing and picture.

This is a local collection of skills and media tools. It is designed for an agent that can see video frames, run local commands and use the Sound connector. The command-line tools perform the deterministic parts. They do not recognize a sport from pixels or contact an audio service on their own.

## Hearing a gesture

In OpenAI’s GPT-Ada demo above, the child behind the glass raises an arm and a wool sleeve rustles. A moment later, the diver presses a glove to her chest. Action to GPT would mark those gestures separately, listen for what the recording already captured and use GPT Sound to add only the missing effects.

## Start here

Open this folder as a project and use [the director](skills/action-to-gpt/SKILL.md). The directory `skills/` contains the complete suite. The project-local `.agents/skills` link points to it. Keep the folders together. If your host does not discover the link, point the agent to the director's file explicitly.

The Codex invocation is `$action-to-gpt`. The visual comparison uses `/action-to-gpt` as the name displayed on screen.

### Local environment

Use Python 3.11 or later with NumPy, SciPy and Pillow, plus FFmpeg and FFprobe on PATH. The optional comparison also needs libx264. A host with the GPT Sound skill is needed only to make new effects. Existing WAVs and offline evals work without credentials.

From the project root on macOS or Linux, create an isolated environment if needed.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
```

For a plan without generation, use the following request.

> Use $action-to-gpt to inspect this video and give me a cue sheet and the missing Sound requests. Stop before generating or rendering anything.

The [command guide](skills/action-to-gpt/references/commands.md) explains the private session, frame sheets, routing input and render commands. [A short boxing example](examples/boxing.json) illustrates how to mark an audible block, a miss, a connected punch and an occluded hand. Its frame numbers and waveform anchors are examples only.

## How a clip moves through the suite

1. **Inspect.** Index the source by presentation timestamps. Create small overview sheets, a synchronized stereo bed and a private fingerprint. Confirm the audio track.
2. **Route.** The agent records what is visible in consecutive frame ranges. A local selector maps the evidence to one lead specialist per range. A montage can use several specialists without retiming the footage.
3. **Spot.** Distinguish the approach, actual contact, recoil and material response. Keep explicit silent decisions for misses, uncertain events and sounds already clear in the source.
4. **Generate and mix.** Use Sound for missing effects. Choose individual gestures from each WAV. Align the attack to the picture and balance it against the existing recording. Keep private takes and continuation state outside the package.
5. **Evaluate.** Check the master, picture, encoded alignment and decision quality. Use a separate listening review for physical realism. Deliver only the requested media.

## Skill directory

| Skill | Responsibility |
| --- | --- |
| [action-to-gpt](skills/action-to-gpt/SKILL.md) | Direct the job and route by scene |
| [action-to-gpt-boxing](skills/action-to-gpt-boxing/SKILL.md) | Punches, blocks, misses, canvas, ropes and breaks |
| [action-to-gpt-mma](skills/action-to-gpt-mma/SKILL.md) | Kicks, clinches, entries, landings and cage motion |
| [action-to-gpt-soccer](skills/action-to-gpt-soccer/SKILL.md) | Touches, turf, saves, posts and nets |
| [action-to-gpt-basketball](skills/action-to-gpt-basketball/SKILL.md) | Dribbles, gathers, shoes, glass and rim |
| [action-to-gpt-tennis](skills/action-to-gpt-tennis/SKILL.md) | Strings, ball paths, bounces and court surfaces |
| [action-to-gpt-skateboarding](skills/action-to-gpt-skateboarding/SKILL.md) | Wheels, deck, airtime, slides and landings |
| [action-to-gpt-motorsport](skills/action-to-gpt-motorsport/SKILL.md) | Engine load, tire grip and listening perspective |
| [action-to-gpt-foley](skills/action-to-gpt-foley/SKILL.md) | Other actions, props, materials and ambiguous scenes |
| [action-to-gpt-mix](skills/action-to-gpt-mix/SKILL.md) | Sound requests, take selection, level revisions and delivery |
| [action-to-gpt-comparison](skills/action-to-gpt-comparison/SKILL.md) | Optional original-to-improved vertical sweep |
| [action-to-gpt-evals](skills/action-to-gpt-evals/SKILL.md) | Offline checks, independent annotations and listening rubric |

## Outputs

- The **clean mix** is a stereo 48 kHz, 24-bit WAV. When the input picture is MP4-compatible, the clean video export copies it and adds one AAC mix. Original files stay untouched.
- The optional **comparison** plays once. The divider starts at 80/20, crosses on a chosen beat and reveals the original color on the enhanced side. The baselines share one gain setting. See [comparison limits](skills/action-to-gpt-comparison/references/reveal.md).
- Each named render keeps its own plan, routing, effects stem and measurements in the private work folder. The [cue contract](skills/action-to-gpt/references/cues.md) explains timing and supported controls.

## Evaluation

The suite includes [routing cases](evals/routing.json), [agent scenarios](evals/scenarios.json), contract checks and temporary media fixtures. None of the offline commands submits a provider request. Use them when you want to check a local change.

```sh
python3 evals/run.py
python3 -m unittest discover -s tests
```

For a real clip, follow the [evaluation guide](skills/action-to-gpt-evals/SKILL.md). Report measurements separately from listening judgments. A regression pass does not certify that a mix sounds realistic.

## Add a discipline

Create a sibling skill named `action-to-gpt-<discipline>` with a `SKILL.md` and `agents/openai.yaml`. Register discriminating evidence in [routes.json](skills/action-to-gpt/references/routes.json). Describe the observable contact, at least one tempting false positive, microphone perspective, a Sound brief and a review check. Reuse the common cue contract. Add a positive case, an ambiguous counterexample and a scene-level acceptance scenario.

## License

This project’s original work is available under the [MIT License](LICENSE). The license excludes the footage and audio from OpenAI’s demo, including the footage in the animated preview.
