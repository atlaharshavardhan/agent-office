import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { DogBetter } from './DogBetter';
import { hash } from '../lib/anim';

/* Hook, 29 Nov (Harsh's 15 Nov reference): the instant after he taps Send. The photo, glowing with a gold edge, shoots across a dark screen on a streak of light
   (speed lines, lens flare), then a white flash cuts to her notification. As if the message is going very fast. 0.7 s. 9:16. */
export const HOOK_FLASH_FRAMES = 21;
const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); };
export const HookFlash: React.FC = () => {
  const f = useCurrentFrame(), u = f / (HOOK_FLASH_FRAMES - 1), e = u * u * (0.35 + 0.65 * u);            // slow start, then it rockets away
  const x = 250 + 900 * e + 120 * u, y = 1260 - 760 * e - 90 * u, s = 1.25 - 0.55 * e, ang = -40, o = sm(f / 2.5), flash = sm((u - 0.6) / 0.28);
  return (<AbsoluteFill style={{ background: 'radial-gradient(120% 80% at 50% 55%, #141018 0%, #07060c 60%, #020204 100%)' }}>
    <svg width={1080} height={1920} style={{ position: 'absolute' }}>
      <defs>
        <linearGradient id="hfT" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#ffb21a" stopOpacity={0} /><stop offset="0.7" stopColor="#ffc94a" stopOpacity={0.75} /><stop offset="1" stopColor="#fff3c4" stopOpacity={1} /></linearGradient>
        <radialGradient id="hfF"><stop offset="0" stopColor="#ffffff" stopOpacity={0.95} /><stop offset="0.25" stopColor="#cfe0ff" stopOpacity={0.55} /><stop offset="1" stopColor="#7fa0ff" stopOpacity={0} /></radialGradient>
        <radialGradient id="hfG"><stop offset="0" stopColor="#ffd86a" stopOpacity={0.55} /><stop offset="1" stopColor="#ffb21a" stopOpacity={0} /></radialGradient>
        <filter id="hfB"><feGaussianBlur stdDeviation="9" /></filter>
      </defs>
      {/* speed lines rushing past */}
      {Array.from({ length: 26 }).map((_, k) => { const p = ((hash(k) + u * (1.6 + hash(k + 5) * 2.2)) % 1), lx = -200 + hash(k + 9) * 1500, ly = 2100 - hash(k + 3) * 2300, L = 140 + hash(k + 7) * 380, d = p * 1500;
        return <line key={k} x1={lx + d * 0.766} y1={ly - d * 0.643} x2={lx + (d + L) * 0.766} y2={ly - (d + L) * 0.643} stroke={k % 4 ? '#ffe2a0' : '#bcd0ff'} strokeWidth={2 + hash(k + 1) * 3} strokeLinecap="round" opacity={(0.1 + 0.28 * hash(k + 2)) * o * (0.4 + 0.6 * u)} />; })}
      <g opacity={o}>
        {/* the streak of light behind the photo */}
        <g transform={`translate(${x} ${y}) rotate(${ang})`}><rect x={-1500} y={-34} width={1500} height={68} fill="url(#hfT)" filter="url(#hfB)" /><rect x={-1300} y={-12} width={1300} height={24} fill="url(#hfT)" /><rect x={-700} y={-70} width={700} height={140} fill="url(#hfT)" opacity={0.25} filter="url(#hfB)" /></g>
        {/* lens flare on the streak */}
        <circle cx={x - 300 - 200 * u} cy={y + 250 + 170 * u} r={170} fill="url(#hfF)" /><circle cx={x - 470 - 260 * u} cy={y + 395 + 220 * u} r={70} fill="url(#hfF)" opacity={0.6} /><circle cx={x - 160} cy={y + 134} r={36} fill="#ffffff" opacity={0.28} />
        {/* the photo: gold edge, glowing */}
        <g transform={`translate(${x} ${y}) rotate(${-7 + 5 * u}) scale(${s})`}>
          <circle r={420} fill="url(#hfG)" />
          <rect x={-212} y={-212} width={424} height={424} rx={44} fill="none" stroke="#ffd23a" strokeWidth={18} opacity={0.45} filter="url(#hfB)" />
          <svg x={-200} y={-200} width={400} height={400} viewBox="0 0 190 190"><clipPath id="hfC"><rect x={0} y={0} width={190} height={190} rx={18} /></clipPath><g clipPath="url(#hfC)"><DogBetter /></g></svg>
          <rect x={-200} y={-200} width={400} height={400} rx={38} fill="none" stroke="#ffe27a" strokeWidth={5} />
        </g>
      </g>
    </svg>
    <AbsoluteFill style={{ background: '#fff8e0', opacity: flash }} />
  </AbsoluteFill>);
};
