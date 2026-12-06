# TESLA REALITY VIEW – "The Camera That Doesn't Exist" (InvisiTech Short / Reel)

Latest approved video: `final/Tesla_Short_HF_40s_v10_gapfix.mp4`. It is 1080×1920 at 30fps, exactly 40s (1200 frames), and its loudness is about -15 LUFS.

## Owner's working rules (follow these)
- **Images first.** Show still frames before rendering. Render a video only when Harsh explicitly says "render".
- **Exact specs.** Always 1080×1920 at 30fps, exactly 40s.
- **Hook.** Do NOT regenerate Scene 1 (the hook).
- **Higgsfield budget.** Before ANY Higgsfield generation, run the `invisitech-credit-budget` skill.
  - Cycle: 30 Nov – 30 Dec 2026.
  - Spent before this handoff: about 242.25 / 400.
  - Under 320 after the generation: go. 320–400: warn. Over 400: stop.
- **Versions.** Never overwrite earlier deliverables; save as v11, v12, and so on.
- **Check before claiming.** Look at rendered frames before saying something is fixed.
- **ElevenLabs.** Voice and SFX go through the session proxy (send header `xi-api-key: dummy`).
  - Voice: Brian, `nPczCjzI2devNBz1zQrb`, model eleven_multilingual_v2.
  - Settings: stability 0.55, similarity 0.8, style 0.2, speaker boost on.
- **Privacy.** Keep the owner's email and personal details private.

## Layout
- `remotion/`: the Remotion project.
  - Main composition `TeslaShort-HF-42s` (in `src/TeslaV3.tsx`, registered in `src/Root.tsx`), base video `public/base_v3e.mp4`.
  - `src/FsdView2.tsx` is the in-car screen: a dark-mode Tesla-style 3D view with a blue chevron path, a blue glow under the black ego car, grey cars with red tail lights, and grey mannequin pedestrians. It is pre-rendered to `public/screen_fsd2.mp4`.
- `audio/voice/`: Brian narration lines.
  - `narration_brian4_norm.wav` is the full 40s narration in use.
  - `lines.txt` has the script. The current line 9 is: "So it plans the path: slow down, wait for the pedestrian, then turn." It starts at 29.4s.
- `audio/sfx/`: SFX and ambience mp3s, plus `mix5_final.wav`, the final mix used in v10.
- `audio/mix.py`: rebuilds the mix (SFX placements and horn times are inside it).

## Commands (from `remotion/`)
```
npm install
COMP=TeslaShort-HF-42s node render_whoop.mjs still 830 905      # stills -> out/TeslaShort-HF-42s_<frame>.png
COMP=FsdView2 node render_whoop.mjs && cp out/FsdView2_silent.mp4 public/screen_fsd2.mp4   # after editing FsdView2.tsx
COMP=TeslaShort-HF-42s node render_whoop.mjs                     # full silent render -> out/TeslaShort-HF-42s_silent.mp4
ffmpeg -i out/TeslaShort-HF-42s_silent.mp4 -i ../audio/sfx/mix5_final.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 40 ../final/Tesla_Short_HF_40s_v11.mp4
```

## Timeline (seconds)
| Time | Section |
|---|---|
| 0–4 | Hook, with HookLock brackets on the car |
| 4–10.4 | Sky view |
| 10.4–13.4 | Eight cameras |
| 13.4–17.6 | Detection boxes |
| 17.6–~26 | Neural-network explainer (time-compressed) |
| ~26–31.2 | In-car dashboard screen |
| 31.2–34.8 | Turn scene |
| 34.8–36.9 | Sky view |
| 36.9–40 | End card: "It's not a camera feed. It's how AI understands the world." plus InvisiTech branding |

Captions are Poppins on dark plates with a blue highlighter on the active word. Keywords are cyan and marked in `LINES` in TeslaV3.tsx with [brackets].

## Recent changes (v8–v10)
- **v8:** in-car screen switched to dark mode, mannequin pedestrians, caption highlighter restored.
- **v9:** dark bezel around the screen overlay, so the base clip's light screen no longer flickers at the edges.
- **v10:** new line 9 (adds "slow down"), moved to 29.4s to close a 1.6s silent gap; captions and mix updated.

## Open notes
- The "TheInvisiTech" watermark overlaps the left edge of the car screen during the in-car shots. Harsh hasn't asked for a change yet.
