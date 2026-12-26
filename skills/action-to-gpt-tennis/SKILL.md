---
name: action-to-gpt-tennis
description: Follow tennis rallies, serves and practice drills to time racket strikes, bounces, net cords, volleys and surface-specific footwork from the actual picture.
---

# Tennis

Follow the assigned range or [inspect the video](../action-to-gpt/references/commands.md). Hand back [events](../action-to-gpt/references/cues.md) in ball-path order. Identify the surface and listening position first.

- Separate toss, leg drive, ball contact, landing, service-box bounce and return. A tossed ball can be caught without serving. Use the first change in speed or direction at the strings as the anchor. Motion blur can hide the exact ball, so compare the incoming and outgoing paths.
- Use `clean` for a centered strike, `glance` for a slice or framing contact, and `block` for a short defensive deflection. Record the actual string response. A flat serve may be sharp and compact. A brushed topspin hit can have a longer friction component.
- A bounce and racket strike are separate. A volley skips the incoming ground bounce. A half-volley may have two closely spaced transients. Preserve the order even if the time between them is tiny.
- A net cord gives a muted tick and can change the ball's direction. Add a net flutter only if it moves. A court-line call, grunt or cheer stays in the source.
- Use clay scrapes, hard-court grip chirps or damped grass plants as appropriate. Pan relative to the listening position and preserve the observed near and far player levels. Replays inherit their own display timing.

## Sound brief

> Tennis racket and felt ball recorded courtside. Short isolated centered string pops with a little frame resonance, a soft blocked volley, then a brushing slice. Real outdoor decay, clean gaps, no players speaking, crowd or music.

For bounces, request an independent ball-on-surface recording. Check the sequence aloud as contact, bounce, return. Shorten it where a volley intercepts the ball.
