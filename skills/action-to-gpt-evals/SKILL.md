---
name: action-to-gpt-evals
description: Evaluate Action to GPT routing, physical cue choices, sync, mix balance and exported picture fidelity. Use for an offline regression run, a reference-annotated clip, or a blind comparison between renders. Report unavailable evidence explicitly.
---

# Sound Evals

Pick the requested scope. A review must not trigger generation, edit a delivery or upload media. Keep test cases separate from production sessions.

## Evaluate a render

Use the [session contract](../action-to-gpt/references/cues.md). Run from the package root with an existing named render.

```sh
python3 skills/action-to-gpt-evals/scripts/evaluate.py "$W" first --report "$W/first-eval.json"
```

Add `--truth "$W/independent.json"` if a reviewer labeled the picture independently. Use [the annotation format and limits](references/review.md). Review the actual delivered file. A WAV-only check says nothing about the encoded MP4. When both exports exist, inspect their separate metrics.

- A clock error, extra picture cut, silent expected effect, new phantom strike or substituted original is a blocking defect. Report frame, expected behavior, evidence and the smallest corrective change. Never compensate for picture drift by arbitrarily shifting every effect.
- A large limiter reduction, a change in the bed or weak correlation deserves investigation. Inspect representative windows before changing gain. A deliberate silent scene may have no meaningful audio correlation.
- Without independent annotations, the script checks internal consistency, not whether the agent recognized the right contact. Without listening, leave realism and intelligibility pending. A clean automatic pass is not a listening score.

## Evaluate routing and decision policies

Run `python3 evals/run.py` for the offline cases. Use `python3 -m unittest discover -s tests` for temporary media fixtures. These checks do not invoke a model. Use the [scenario set](../../evals/scenarios.json) to assess a skill's reasoning separately. Give the evaluated agent the request and an appropriate authorized clip without the answer key. Compare the saved plan and outputs against the acceptance criteria.

## Compare versions

For a fair audition, match the dialogue or a shared bed region, keep pictures and start times identical and conceal version labels. Randomize A and B per listener. Listen once at normal speed, once in mono and once on a small speaker if available. Identify false positives before judging loudness or excitement. Use the rubric and give concrete timecodes. The branded slider is a demonstration and cannot serve as a blind trial.

Report measured checks, human judgments, and pending checks separately. Do not invent a listener, a pass rate, a provider run or a source label.
