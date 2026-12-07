#!/bin/bash
# Three first-person reference frames for the hook (same suit, hands, legs, camera and black hole in all three).
# Usage: ./pov_reference_frames.sh BLENDER_PYTHON WORK_DIR      -> hook_ref_1.png, hook_ref_2.png, hook_ref_3.png here
PY=$1; W=$2; mkdir -p "$W"
COMMON="PV_SPREAD=4 PV_THIGH=-80 PV_KNEE=26 PV_KEY=0.55 PV_FILL=0.8 PV_PCT=100"
#                     time  arms (left: AX AZ FX FZ | right: AX AZ FX FZ)                                           extra
render() { env $COMMON $3 "$PY" pov_hook.py still "$W/l_$2.png" "$2" 48 > "$W/log_$1.txt" 2>&1; }
# 1 initial floating: relaxed hands either side of the boots, hole at its starting size
render 1 0.3 "PV_AXL=-26 PV_AZL=-37 PV_FXL=3 PV_FZL=-20 PV_AXR=-32 PV_AZR=-31 PV_FXR=10 PV_FZR=-2" &
# 2 reaching forward: both hands lift toward the hole, knees still gently bent, hole larger
render 2 3.4 "PV_AXL=-36 PV_AZL=-31 PV_FXL=12 PV_FZL=-6 PV_AXR=-42 PV_AZR=-29 PV_FXR=18 PV_FZR=1" &
# 3 accelerating: arms drift back and out, legs trail with deeper knee bends, dust streaks past
render 3 4.6 "PV_AXL=-16 PV_AZL=-34 PV_FXL=-6 PV_FZL=-8 PV_AXR=-22 PV_AZR=-34 PV_FXR=0 PV_FZR=-2 PV_KNEE=34 PV_SHUTTER=0.5" &
wait
"$PY" - "$W" <<'P'
import sys, cv2, numpy as np
sys.path.insert(0, "."); import compose_pov_hook as c
W_ = sys.argv[1]; stars = cv2.imread(f"{c.D}/stars.png").astype(np.float32) / 255.0; alpha = c.alpha_map()
for n, t in ((1, 0.3), (2, 3.4), (3, 4.6)):
    lay = cv2.imread(f"{W_}/l_{t}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    cv2.imwrite(f"hook_ref_{n}.png", c.frame(t, c.source_frame(t), alpha, stars, lay)); print("REF", n, flush=True)
P
