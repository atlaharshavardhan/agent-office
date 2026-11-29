import React from 'react';
import { AbsoluteFill } from 'remotion';

/* The mood pass for the two hook rooms (Harsh, 29 Nov: "make the design better"): the same rooms, but at night:
   a cool dark wash over everything, a warm pool of light from the desk lamp, a soft glow from the phone, and dark corners.
   lx, ly = the lamp's bulb; px, py = the phone; phone = how strongly the phone glows (0 to 1). */
export const RoomMood: React.FC<{ lx: number; ly: number; px: number; py: number; phone?: number; day?: boolean }> = ({ lx, ly, px, py, phone = 0.3, day = false }) => day ? (<>
  {/* afternoon (London, 3:42 pm): no darkness: low golden light falls in through the window and across the desk, only a very soft edge */}
  <AbsoluteFill style={{ background: `linear-gradient(200deg, rgba(255,214,150,.34) 0%, rgba(255,200,130,.16) 38%, transparent 62%)`, mixBlendMode: 'screen' }} />
  <AbsoluteFill style={{ background: `radial-gradient(circle 300px at ${px}px ${py}px, rgba(255,255,255,${phone * 0.7}), transparent 70%)`, mixBlendMode: 'screen' }} />
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse 90% 75% at 50% 52%, transparent 62%, rgba(40,20,30,.24) 100%)' }} />
</>) : (<>
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 700px 900px at ${lx - 120}px ${ly + 330}px, rgba(255,255,255,1) 0%, rgba(214,206,236,1) 45%, rgba(150,142,196,1) 100%)`, mixBlendMode: 'multiply' }} />
  <AbsoluteFill style={{ background: `radial-gradient(ellipse 520px 640px at ${lx}px ${ly + 240}px, rgba(255,176,90,.3), rgba(255,150,60,.08) 60%, transparent 80%)`, mixBlendMode: 'screen' }} />
  <AbsoluteFill style={{ background: `radial-gradient(circle 330px at ${px}px ${py}px, rgba(190,215,255,${phone}), transparent 70%)`, mixBlendMode: 'screen' }} />
  <AbsoluteFill style={{ background: 'radial-gradient(ellipse 82% 68% at 50% 55%, transparent 55%, rgba(6,4,20,.5) 100%)' }} />
</>);
