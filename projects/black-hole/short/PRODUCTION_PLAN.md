# InvisiTech — "What Happens If You Fall Into a Black Hole?" — production plan

Format: 1080×1920, 30 fps, about 48 s. One astronaut, the same asset, in every scene.

## 1. Asset assessment (inspected, not assumed)

| Asset | Where | Reusable? |
|---|---|---|
| Rigged astronaut (Blender) | `astronaut_rig/astronaut_rigged.blend` (rebuilt by `astronaut_rig/rig_and_stand.py`; also `astronaut_rigged_standing.glb`) | **Yes, fully.** Armature `AstroRig` (pelvis, spine, chest, neck, head, both arms and legs) plus the skinned, textured mesh. Every scene appends this file; nothing is remodelled. |
| Scene 1 video | `astronaut_composite/blackhole_astronaut_9x16_v4.mp4` (13.17 s, **24 fps**) | Yes. It is a 2D composite, not a 3D scene: stock black hole footage + astronaut render layer + shuttle + flame. It can be re-timed and re-composited (`compose_v4.sh`), but its camera cannot be moved. |
| Scene 1 layers | astronaut PNG sequence (316 frames, scratch dir), `shuttle_side.png`, `flame_level.png`, cleaned background | Yes, for re-compositing at 30 fps. The astronaut sequence lives in the session scratch folder and is rebuilt by `render_astronaut_layer.py` if lost. |
| NASA "Orbiting a bare black hole" | uploaded HD mp4 (1920×1080, 29.97 fps, 15 s) and the 4K .mov | Yes, as the Scene 2 background. Credit NASA's Goddard Space Flight Center. |
| Glowing-gas shaders | `blender_cinematic/build_cinematic.py` (`annulus()`, `gas_material()`) | Yes. Scene 3 imports them so the disk and halo match across scenes. |
| Shuttle | `shuttle_side.png` render + the uploaded GLB | Scene 1 only. |

Two things to settle before publishing: the Scene 1 background is a stock clip whose licence is unconfirmed, and the astronaut model looks AI-generated, so check its source terms.

## 2. Timeline and shot list

| Time | Scene | Shots (astronaut visible in every one) |
|---|---|---|
| 0–13.0 | 1. Approach | Existing v4: shuttle crosses, astronaut drops and falls toward the hole. Conform 24→30 fps, trim to 13.0 s. |
| 13.0–20.0 | 2. Gravitational lensing | A (13–16.5) medium from behind, astronaut in the lower third over the NASA footage. B (16.5–18.5) helmet close-up, the warped hole reflected in the visor. C (18.5–20) back behind him, hole larger. |
| 20.0–28.0 | 3. Event horizon | A (20–25.5) one take from behind, camera closes from 6.0 to 2.8 units while the hole grows until black fills the frame. B (25.5–26.8) helmet close-up as the light dies. C (26.8–28) wide, astronaut inside against a faint blue interior. **Built: `scene3_event_horizon.py`.** |
| 28.0–38.0 | 4. Spaghettification | A (28–31) full body, feet toward the centre. B (31–34.5) close on legs and boots as they lengthen. C (34.5–38) wide, the whole body drawn into a long thin strand, helmet still recognisable at the top. |
| 38.0–48.0 | 5. Singularity | A (38–43) camera pulls away, astronaut shrinks toward a bright, heavily distorted centre. B (43–46) light and darkness close over him. C (46–48) hold on the abstract centre, title question. |

## 3. Scene 3 — how it is built (done)

Run from `short/`:

```
PY=<blender-python>            # Blender 4.2 python (bpy 4.2)
$PY scene3_event_horizon.py blend                         # writes scene3.blend to open in Blender
$PY scene3_event_horizon.py still out.png 3.0 32          # one frame at t = 3.0 s
S3_PCT=67 $PY scene3_event_horizon.py anim frames 1 240 20   # fast pass, 720×1280, resumable
$PY scene3_event_horizon.py anim frames 1 240 32             # full 1080×1920
ffmpeg -framerate 30 -start_number 1 -i frames/f_%04d.png -vf scale=1080:1920:flags=lanczos \
       -c:v libx264 -crf 15 -preset slow -pix_fmt yuv420p scene3_event_horizon_v1.mp4
```

Scene layout (Blender units; the astronaut is 1.2 tall):

- Hole centre `H = (0, 60, 7)`, shadow radius `R = 8`. The hole sits above the astronaut's path so that, in a vertical frame, he stays in the lower third and the hole fills the rest.
- **Lensed stars:** a plane behind the hole whose shader samples a star field through the point-lens map `beta = r − R²/r`, so stars near the shadow smear into arcs, as in the NASA footage.
- **Event horizon:** a black disc. Its material carries the faint blue interior streaks, driven by `interior_level(t)`.
- **Photon ring, lensed halo, near half of the disk:** emission meshes using `gas_material()`. They are the real light sources on the astronaut, so his lighting changes as he passes them.
- **Astronaut:** appended from `astronaut_rigged.blend`, decimated once to 40 %, posed each frame by `pose_astronaut()` (the same weightless drift used in Scene 1), facing the hole.

Animation keys (scene time `t`, seconds; frame = `t × 30 + 1`):

| Quantity | Keys |
|---|---|
| Distance astronaut→hole | 62 at 0 s, 22 at 3.5 s, 4.3 at 5.5 s, 3.4 at 8 s (interpolated in log space) |
| Camera, shot A (0–5.5) | 35 mm; behind him at 6.0 → 2.8 units, 1.5 up, tilted 8° upward |
| Camera, shot B (5.5–6.8) | 65 mm; 1.9 → 1.65 units in front of the helmet, slightly to the side |
| Camera, shot C (6.8–8) | 35 mm; 6.2 → 7.8 units behind him |
| Outside light `light_level` | 1.0 until 4.6 s, falls to 0.04 by 6.4 s (disk, halo, ring, stars, key light all scale with it) |
| Interior glow `interior_level` | 0 until 5.0 s, 1.0 by 6.6 s |

Render settings: Cycles (CPU), 20–32 samples with denoising, AgX "Medium High Contrast", fog-glow glare (threshold 1.0, mix −0.35), 1080×1920, 30 fps, PNG sequence then H.264 CRF 15.

## 4. Scene 2 — plan (not built yet)

Background: NASA HD clip, frames 0–7 s, scaled to fill 1920 px height and cropped to 1080 wide, hole kept in the upper half.
Astronaut: rendered from the same rig on a transparent film and composited (same method as Scene 1), 210 frames at 30 fps.
- Shot A/C: from behind, medium. Lit by a cool-blue key from the hole's direction to match the NASA palette at 13 s, warming toward tan by 20 s, so it hands over to Scene 3's warm disk.
- Shot B: helmet close-up. Map the NASA clip onto a large emission plane in front of him so the visor genuinely reflects the warped hole.

## 5. Scene 4 — plan

Same rig, inside the interior set from Scene 3 shot C (the blue streak backdrop), feet pointing at the centre.
Stretch method, in Blender: scale the leg and spine bones along their length with keyframes, more at the feet than at the head (shin and foot ×4–5, thigh ×3, pelvis/spine ×2, chest ×1.4, head ×1.05), and squeeze the same bones sideways (×0.5–0.7). This mirrors the physics: the pull is stronger nearer the centre, so the feet lead, and the body is also compressed from the sides. Textures stretch with the mesh, which sells the effect without looking like a cartoon squash.
Keys: 0–3 s ×1.0 → ×1.3; 3–6.5 s → ×2.5; 6.5–10 s → ×5 with the camera pulling back to hold him in frame.

## 6. Scene 5 — plan

Camera pulls away while the astronaut strand shrinks toward a small, intensely bright, swirling point built from the same gas shader, with the lensed-star shader wrapped tightly around it. Darkness and glare close in; end on the abstract glow. On-screen text carries the honest ending: "What happens at the singularity? We still don't know."

## 7. Accuracy notes for the narration

- **Crossing the horizon:** for a large black hole nothing special is felt at the horizon, and light from outside still falls in after you. The fade to darkness in Scene 3 is a storytelling choice; the line "not even light can escape" is correct as written, since it is about light going outward.
- **Spaghettification "inside":** true for a supermassive black hole. For a small one it happens before the horizon. One extra word in the narration ("a giant black hole") makes the script exact.
- **Singularity:** never observed. Scene 5 is deliberately abstract.

## 8. Final assembly

```
# conform Scene 1 to 30 fps and 13.0 s, then concatenate the five scenes and add narration/music
ffmpeg -i astronaut_composite/blackhole_astronaut_9x16_v4.mp4 -vf fps=30 -t 13 -c:v libx264 -crf 15 s1.mp4
```

Files required at assembly: `s1.mp4`, `scene2_*.mp4`, `scene3_event_horizon_v1.mp4`, `scene4_*.mp4`, `scene5_*.mp4`, narration audio, captions.
