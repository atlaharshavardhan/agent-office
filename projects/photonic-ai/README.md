# Photonic AI — InvisiTech Short

AI computing with light instead of electrons.

## Format
- Vertical 9:16 Short, 1080x1920, 30 fps
- Safe area: key content in the middle ~60%; Shorts UI covers the bottom ~20-25% and the right side

## Workflow rules
- Show still images for approval before rendering any video. Short replies.
- "note it" = record the instruction only; render only on "render".
- Prefer free local tools (Blender, OpenCV/ffmpeg compositing).
- **Never generate on Higgsfield without explicit permission for that specific generation.** Show the budget and cost, then wait for a yes. A prompt or brief alone is not permission.
- Higgsfield only when asked: run `invisitech-credit-budget` first, show the budget, report actual cost after.
- Commit and push as we go; no PRs unless asked.

## Audio and captions
- Narration: Kokoro (local) voice `am_michael`, ~1.1x speed
- Mix: narration peaks ~-4 dB; music -24 to -20 dB under voice, -18 to -14 dB in gaps; SFX -25 to -18 dB
- Captions: 2-3 word chunks, white with key words in gold, in the middle band

## Layout
- `scenes/` — one folder per scene (notes, stills, renders)
- `assets/images`, `assets/audio/{narration,music,sfx}` — shared assets
- `scripts/` — compositing, mix and caption scripts (adapted from `projects/black-hole/`)
- `final/` — final assembly

## Scenes
_Waiting for scene 1._

## Notes
- Scene 1: no voiceover and no sound; add chip text "AI PROCESSOR" (orange) and "PHOTONIC AI CHIP" (blue) like the refs. See scenes/01-photonic-chip/NOTES.md.
