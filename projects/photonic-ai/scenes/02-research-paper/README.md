# Scene 2 — Research breakthrough (6 s)

| Time | Part | Source |
|---|---|---|
| 0–2 s | A — photonic chip, laser travelling | existing hook (`../01-photonic-chip/video/hook_7s_1080x1920_30fps.mp4`, 5.0–7.0 s) |
| 2–4 s | B — journal-page insert | **Blender** (this folder), 60 frames |
| 4–6 s | C — back to the chip, push toward the optical pathways | existing hook, 4.6–7.0 s, slow push |

## Files
- `build_scene.py` — builds the whole Blender scene (page + two loose sheets, paper material, lights, camera, animation) and renders.
- `make_page_texture.py` — draws the page (Nature · April 2025 · title · RESEARCH BREAKTHROUGH · PHOTONIC AI; body = unreadable grey bars) → `textures/page_nature_2025.png`.
- `textures/fonts/` — Source Serif Pro / Source Sans Pro (SIL Open Font License).
- `scene_02_research_paper.blend` — editable project (objects, materials, lights, keyframes).
- `stills/` — preview frames; `stills/reference_target.png` is the look reference.
- `assemble_scene2.sh` — joins A + B + C into the 6 s scene.

## Look controls (top of `build_scene.py`)
`TILT` camera angle from the page normal, start → end (35° → 8°, ends almost frontal) ·
`PAGE_ROLL` page tilt (12° → 10°) · `DIST` camera distance start → end (push-in) ·
`MOVE` frames of the main move · `SHIFT` framing offset · `LIGHT_SCALE` overall brightness.

## Re-render
Needs Blender 4.2+ (tested with 5.2 LTS as the `bpy` module).
```bash
python3 make_page_texture.py                      # only if the page text changes
blender -b -P build_scene.py -- --frames 1,15,30,45,60 --out stills          # preview stills
blender -b -P build_scene.py -- --anim --samples 64 --out render/frames \
        --save scene_02_research_paper.blend                                  # 60 RGBA frames
# (or: python build_scene.py ... with `pip install bpy`)
```
About 60 s/frame on a 4-core CPU at 64 samples; a GPU is much faster (set `scn.cycles.device = "GPU"`).

## Outputs
```bash
# black (#030407) MP4 of the insert
ffmpeg -f lavfi -i color=0x030407:s=1080x1920:r=30:d=2 -framerate 30 -i render/frames/frame_%04d.png \
  -filter_complex "[0][1]overlay=format=auto,format=yuv420p" -frames:v 60 -c:v libx264 -crf 14 render/paper_insert_2s_black.mp4
# transparent ProRes 4444 for the editor
ffmpeg -framerate 30 -i render/frames/frame_%04d.png -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le render/paper_insert_2s_alpha.mov
# full 6 s scene
./assemble_scene2.sh
```

## Editing the transitions by hand (Premiere / Resolve / CapCut)
1. V1: hook 5.0–7.0 s at 0:00–2:00.
2. V1: `paper_insert_2s_black.mp4` (or the alpha .mov over a #030407 solid) at 2:00–4:00. Cross-dissolve ~8 frames, centred on the cut; optionally ramp a Gaussian blur 0 → 20 px on the outgoing chip for the last 6 frames.
3. V1: hook 4.6–7.0 s at ~3:27. Scale keyframes 100% → 132% with ease-in, anchor on the waveguide split (about 53% across, 45% down), so the camera seems to move into the optical pathways. Cross-dissolve / zoom-in transition ~10 frames.
4. Keep the result silent; total 6:00.
