import React from 'react';
import { AbsoluteFill } from 'remotion';

/* The mood pass for the two hook rooms (Harsh, 29 Nov: "make the design better"): the same rooms, but at night:
   a cool dark wash over everything, a warm pool of light from the desk lamp, a soft glow from the phone, and dark corners.
   lx, ly = the lamp's bulb; px, py = the phone; phone = how strongly the phone glows (0 to 1). */
export const RoomMood: React.FC<{ lx: number; ly: number; px: number; py: number; phone?: number }> = ({ lx, ly, px, py, phone = 0.3 }) => (<>
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 700px 900px at ${lx - 120}px ${ly + 330}px, rgba(255,255,255,1) 0%, rgba(214,206,236,1) 45%, rgba(150,142,196,1) 100%)`, mixBlendMode: 'multiply' }} />
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 520px 640px at ${lx}px ${ly + 240}px, rgba(255,176,90,.3), rgba(255,150,60,.08) 60%, transparent 80%)`, mixBlendMode: 'screen' }} />
  <AbsoluteFill style={{ background: `radial-gradient(circle 330px at ${px}px ${py}px, rgba(190,215,255,${phone}), transparent 70%)`, mixBlendMode: 'screen' }} />
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse 82% 68% at 50% 55%, transparent 55%, rgba(6,4,20,.5) 100%)' }} />
</>);
