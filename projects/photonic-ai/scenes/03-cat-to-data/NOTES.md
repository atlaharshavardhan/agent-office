# Scene 3 — Cat photo → pixels → numbers → binary (8 s, Blender, free)

Reference: user's screenshots of a dog-photo explainer (photo in square frame → wall of tiles →
tiles with 0-255 values → tiles with 8-bit binary → pull back over a slope of tiles).
Ours: cat instead of dog, cyan/blue glow instead of gold, same camera angles, ends heading to the photonic chip.

## Timing (8.0 s = 240 frames, 1080x1920, 30 fps) — updated per user: cat image first, scan, then square frame
- 0.0–1.2 s  the cat image on its own, full and clear
- 1.2–2.4 s  a cyan scan line sweeps over the cat (being "read")
- 2.4–3.2 s  the scanned image snaps into a square frame on black (like the reference's photo frame)
- 3.2–4.4 s  the framed photo breaks into thousands of glowing tiles, camera tilts back, cat still visible
- 4.4–5.6 s  low-angle close-up, tiles show real pixel values 0–255
- 5.6–6.8 s  same angle, numbers flip to their 8-bit binary
- 6.8–8.0 s  pull back, diagonal slope of binary tiles on dark blue, toward the chip

## Open questions
- Which cat photo (2 already generated on Higgsfield 2026-12-10, 1.5 credits; not downloaded yet)
- Include "000 ms" timer / big counter like the reference, or clean?

## Rules
- No Higgsfield generation without an explicit yes naming Higgsfield + cost.
- Stills for approval before rendering video.

`build_refs.py` = earlier 3D-cat reference builder (superseded by the photo-wall approach).
