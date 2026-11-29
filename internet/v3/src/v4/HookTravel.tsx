import React from 'react';
import { AbsoluteFill, Sequence, useCurrentFrame } from 'remotion';
import { lerp, easeInOut, clamp01, hash } from '../lib/anim';
import { Planet, ov, project, ll, R, MAIN } from './Planet';
import { routeAt, LL } from '../tail/Globe';
import { DogBetter } from './DogBetter';

/* Part 2 hook v12, the globe shot: the light travels the whole route Hyderabad to London at a steady, slightly slow pace
   and the CAMERA travels with it (Harsh, 28 Nov): same purple globe, glossy tags and thin yellow route as the anchor scene, the photo riding the light. 9:16. */
export const HOOK_TRAVEL_FRAMES = 225;   // 7.5 s, played at normal speed (no stretching)
const D = 7.5, T0 = 7.0;
const progSlow = (t: number) => { const u = clamp01(t / D); return 0.985 * (0.82 * u + 0.18 * easeInOut(u)); };
/* fast = the short hook (Harsh 29 Nov): 2.3 s travelling and ZOOMING IN on the light, [cut to the beam of light in the sea cable], then 1.2 s zooming back OUT on the same globe as the light reaches London */
export const HOOK_FAST_A = 54, HOOK_FAST_FRAMES = 105;   // 1.8 s + 1.7 s
const progFast = (t: number) => (t < 1.8 ? 0.44 * (t / 1.8) : 0.62 + 0.365 * clamp01((t - 1.8) / 1.55));
const zoomFast = (t: number) => { const a = clamp01((t - 0.9) / 0.9), b = clamp01((t - 1.8) / 0.6); return t < 1.8 ? a * a * (3 - 2 * a) : 1 - b * b * (3 - 2 * b); };
let FAST = false; const prog = (t: number) => (FAST ? progFast(t) : progSlow(t));
export const HookGlobeTravel: React.FC<{ refLook?: boolean; fast?: boolean }> = ({ refLook = true, fast }) => {
  FAST = !!fast; const f = useCurrentFrame(), t = f / 30, zm = fast ? zoomFast(t) : 0, tt = T0 + t, u = prog(t);
  const head = (x: number) => routeAt(MAIN, prog(x - T0)) as LL;
  ov.lon = null as any; ov.show = () => 1; ov.pins = 0; ov.thin = true; ov.dense = true; ov.real = false; ov.sat = false; ov.blue = false; ov.dy = 0; ov.alt = null; ov.cut = null; ov.ref = refLook;
  ov.u = (x: number) => prog(x - T0);
  ov.cam = (x: number) => { const h = head(x), q = clamp01((x - T0) / D); if (FAST) { const z = zoomFast(x - T0); return { lon: h[0] - 4 * (1 - z), lat: lerp(lerp(8, h[1] * 0.75 + 4, 0.6), h[1], z), d: lerp(19, 11.7, z), fov: 42 }; } return { lon: h[0] - 6 * (1 - q), lat: lerp(8, h[1] * 0.75 + 4, 0.6) , d: (refLook ? 17 : 24) + (refLook ? 3 : 7) * Math.sin(Math.PI * Math.min(1, q * 1.05)), fov: 42 }; };
  const [mx, my, mf] = project(tt, ll(routeAt(MAIN, u) as unknown as LL, R * 1.012));
  /* Harsh 29 Nov: the photo card is smaller, ALWAYS hangs straight below the light (the string just gets shorter near the captions) and sways a little */
  const hang = Math.max(95, Math.min(210, 1330 - my)) + 5 * Math.sin(t * 5.2), sway = 0.09 * Math.sin(t * 2.6), px = mx + Math.sin(sway) * hang, py = my + Math.cos(sway) * hang, o = clamp01(t / 0.4), deg = -sway * 57.3, co = 1 - clamp01(zm * 1.6);
  /* speed lines (Harsh 29 Nov): thin streaks rushing back past the light, along its direction of travel, so the light reads as moving fast */
  const [qx, qy] = project(tt, ll(routeAt(MAIN, Math.max(0, u - 0.012)) as unknown as LL, R * 1.012)), dl = Math.hypot(mx - qx, my - qy) || 1, ux = (mx - qx) / dl, uy = (my - qy) / dl, nx = -uy, ny = ux;
  return (<AbsoluteFill style={{ backgroundColor: '#04061a' }}>
    <Sequence from={-Math.round(T0 * 30)}><Planet /></Sequence>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}><defs><radialGradient id="hg"><stop offset="0" stopColor="#ffffff" stopOpacity={0.95} /><stop offset="0.35" stopColor="#ffe27a" stopOpacity={0.8} /><stop offset="1" stopColor="#ffd23a" stopOpacity={0} /></radialGradient><linearGradient id="hgT" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#ffd23a" stopOpacity={0} /><stop offset="1" stopColor="#fff3c4" stopOpacity={0.9} /></linearGradient></defs>
      {mf && <g opacity={o}>{Array.from({ length: 34 }).map((_, k) => { const ph = (hash(k * 3.1) + t * (1.5 + hash(k + 7) * 1.7)) % 1, off = (hash(k + 2) - 0.5) * (220 + 520 * hash(k + 9)), back = -140 + ph * 900, L = 70 + hash(k + 5) * 210, near = 1 - Math.min(1, Math.abs(off) / 480);
        const x1 = mx - ux * back + nx * off, y1 = my - uy * back + ny * off; return <line key={'sl' + k} x1={x1} y1={y1} x2={x1 - ux * L} y2={y1 - uy * L} stroke={k % 3 ? '#ffe2a0' : '#cfe0ff'} strokeWidth={1.6 + hash(k + 1) * 2.6} strokeLinecap="round" opacity={(0.16 + 0.5 * near) * Math.sin(Math.PI * ph)} />; })}
        <g transform={`translate(${mx} ${my}) rotate(${Math.atan2(uy, ux) * 57.3})`}><rect x={-230} y={-5} width={230} height={10} rx={5} fill="url(#hgT)" /></g>
        <g transform={`translate(${mx} ${my})`}><circle r={(refLook ? 26 : 46) * (1 + 3.2 * zm)} fill="url(#hg)" /><circle r={refLook ? 7 : 9} fill="#fff" /></g>
        <line x1={mx} y1={my} x2={px} y2={py} stroke="#ffc94a" strokeWidth={3} opacity={co} />
        <g opacity={co} transform={`translate(${px} ${py}) rotate(${deg})`} style={{ filter: 'drop-shadow(0 8px 16px rgba(0,0,0,.6)) drop-shadow(0 0 14px rgba(255,201,74,.55))' }}><rect x={-62} y={-62} width={124} height={124} rx={14} fill="#0b1230" stroke="#ffc94a" strokeWidth={4} /><svg x={-56} y={-56} width={112} height={112} viewBox="0 0 190 190"><clipPath id="hpc"><rect x={0} y={0} width={190} height={190} rx={12} /></clipPath><g clipPath="url(#hpc)"><DogBetter /></g></svg></g></g>}
    </svg>
  </AbsoluteFill>);
};
