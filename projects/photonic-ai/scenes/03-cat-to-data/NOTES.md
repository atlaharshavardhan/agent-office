# Scene 3 — Cat photo → pixels → numbers → binary (7 s, Blender, free)

Reference: user's screenshots of a dog-photo explainer (photo in square frame → wall of tiles →
tiles with 0-255 values → tiles with 8-bit binary → pull back over a slope of tiles).
Ours: cat instead of dog, cyan/blue glow instead of gold, same camera angles, ends heading to the photonic chip.

## Timing (7.0 s = 210 frames, 1080x1920, 30 fps)
- 0.0–1.2 s  cat photo in square frame on black, straight on
- 1.2–2.6 s  photo breaks into thousands of glowing tiles, camera tilts back, cat still visible
- 2.6–4.2 s  low-angle close-up, tiles show real pixel values 0–255
- 4.2–5.6 s  same angle, numbers flip to their 8-bit binary
- 5.6–7.0 s  pull back, diagonal slope of binary tiles on dark blue, toward the chip

## Open questions
- Which cat photo (2 already generated on Higgsfield 2026-12-10, 1.5 credits; not downloaded yet)
- Include "000 ms" timer / big counter like the reference, or clean?

## Rules
- No Higgsfield generation without an explicit yes naming Higgsfield + cost.
- Stills for approval before rendering video.

`build_refs.py` = earlier 3D-cat reference builder (superseded by the photo-wall approach).
