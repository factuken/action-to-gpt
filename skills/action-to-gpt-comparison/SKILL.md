---
name: action-to-gpt-comparison
description: Make a requested one-pass before-and-after video comparison with a moving vertical divider and matched commentary. Use for original versus improved sound demos without a rewind.
---

# Sound Comparison

Use this only for an explicit comparison. An ordinary sound enhancement keeps the original picture intact. Work from an original and its [verified render](../action-to-gpt-mix/SKILL.md) at identical times.

1. Select a passage where the same action happens twice or an exchange spans the change. Check that the first contact and the response are visible and that the subject is not hidden behind another person. Prefer a clear side view. Leave context before the attack and follow the reaction. Respect the requested cut and length.
2. Choose the change by ear and picture. Put the center between two informative transients. The first stays in the source and the response reaches the enhanced side. For a 2.5 s change, use the command below. To give the original one more second, move the center to 3.5 s. The clip still runs once.
3. Begin with the original recording and use one common master gain. Do not independently normalize the halves. A short linear blend preserves correlated commentary and avoids doubling the crowd.
4. Follow [the presentation and limitations](references/reveal.md). Validate the exact export with [Sound Evals](../action-to-gpt-evals/SKILL.md). Keep previews and discarded alternatives private.

```sh
python3 skills/action-to-gpt/scripts/action.py compare "$W" first --switch 2.5 --sweep 1.2
```

The standalone output is `renders/first/comparison/comparison.mp4`. For a request covering several selected scenes, prepare one comparison per scene and join them in the requested order. Reset the divider for each scene. Check every join. Do not replace the source with a previous comparison.
