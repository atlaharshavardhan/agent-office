import React from 'react';
import { AbsoluteFill, Sequence, useCurrentFrame } from 'remotion';
import { lerp, easeInOut, clamp01 } from '../lib/anim';
import { Planet, ov, project, ll, R, MAIN } from './Planet';
import { routeAt, LL, LONDON } from '../tail/Globe';
import { DogBetter } from './DogBetter';

/* Part 2 hook v12, the globe shot: the light travels the whole route Hyderabad to London at a steady, slightly slow pace
   and the CAMERA travels with it (Harsh, 28 Nov): same purple globe, glossy tags and thin yellow route as the anchor scene, the photo riding the light. 9:16. */
export const HOOK_TRAVEL_FRAMES = 225;   // 7.5 s, played at normal speed (no stretching)
const D = 7.5, T0 = 7.0;
const progSlow = (t: number) => { const u = clamp01(t / D); return 0.985 * (0.82 * u + 0.18 * easeInOut(u)); };
/* fast = the short hook (Harsh 29 Nov): 2.3 s travelling and ZOOMING IN on the light, [cut to the beam of light in the sea cable], then 1.2 s zooming back OUT on the same globe as the light reaches London */
export const HOOK_FAST_A = 42, HOOK_FAST_FRAMES = 144;   // 29 Nov final: A = 1.4 s (travel + zoom in), then B = 3.4 s (zoom out, the light reaches the London pin at B 1.05 s and RESTS there while 'in the blink of an eye' is said)
const eo = (s: number) => s * s * (3 - 2 * s);
const progFast = (t: number) => (t < 1.4 ? 0.44 * (t / 1.4) : Math.min(1, 0.62 + 0.38 * eo(clamp01((t - 1.4) / 0.8))));
const zoomFast = (t: number) => { const a = clamp01((t - 0.5) / 0.9), b = clamp01((t - 1.4) / 0.9); return t < 1.4 ? eo(a) : 1 - eo(b); };
const lightFast = (t: number): LL => { const end = routeAt(MAIN, 1) as unknown as LL; if (t < 2.2) return routeAt(MAIN, progFast(t)) as unknown as LL; const q = eo(clamp01((t - 2.2) / 0.25)); return [lerp(end[0], LONDON[0], q), lerp(end[1], LONDON[1], q)]; };
/* 'rest' = the v9 hook globe, 5% faster hook (Harsh 29 Nov): the light needs 3.55 s for the whole route, reaches the London pin at 3.8 s and RESTS there (slow push-in) while 'in the blink of an eye' is said */
const TR = 3.55;
const progRest = (t: number) => { const u = clamp01(t / TR); return 0.82 * u + 0.18 * easeInOut(u); };
const lightRest = (t: number): LL => { const end = routeAt(MAIN, 1) as unknown as LL; if (t < TR) return routeAt(MAIN, progRest(t)) as unknown as LL; const q = easeInOut(clamp01((t - TR) / 0.25)); return [lerp(end[0], LONDON[0], q), lerp(end[1], LONDON[1], q)]; };
let FAST = false, REST = false; const prog = (t: number) => (FAST ? progFast(t) : REST ? progRest(t) : progSlow(t));
export const HookGlobeTravel: React.FC<{ refLook?: boolean; fast?: boolean; rest?: boolean }> = ({ refLook = true, fast, rest }) => {
  FAST = !!fast; REST = !!rest; const f = useCurrentFrame(), t = f / 30, zm = fast ? zoomFast(t) : 0, tt = T0 + t, u = prog(t);
  const head = (x: number) => (fast ? lightFast(x - T0) : rest ? lightRest(x - T0) : (routeAt(MAIN, prog(x - T0)) as LL));
  ov.lon = null as any; ov.show = () => 1; ov.pins = 0; ov.thin = true; ov.dense = true; ov.real = false; ov.sat = false; ov.blue = false; ov.dy = 0; ov.alt = null; ov.cut = null; ov.web = null; ov.ref = refLook;
  ov.u = (x: number) => prog(x - T0);
  ov.cam = (x: number) => { const h = head(x), q = clamp01((x - T0) / D); if (REST) { const z0 = x - T0, qq = clamp01(z0 / 3.8); return { lon: h[0] - 6 * (1 - qq), lat: lerp(8, h[1] * 0.75 + 4, 0.6), d: 17 + 3 * Math.sin(Math.PI * Math.min(1, qq * 1.05)) - 1.8 * clamp01((z0 - 3.8) / 3.7), fov: 42 }; } if (FAST) { const z = zoomFast(x - T0); return { lon: h[0] - 4 * (1 - z), lat: lerp(lerp(8, h[1] * 0.75 + 4, 0.6), h[1], z), d: lerp(19, 11.7, z), fov: 42 }; } return { lon: h[0] - 6 * (1 - q), lat: lerp(8, h[1] * 0.75 + 4, 0.6) , d: (refLook ? 17 : 24) + (refLook ? 3 : 7) * Math.sin(Math.PI * Math.min(1, q * 1.05)), fov: 42 }; };
  const [mx, my, mf] = project(tt, ll(fast ? lightFast(t) : rest ? lightRest(t) : (routeAt(MAIN, u) as unknown as LL), R * 1.012));
  /* Harsh 29 Nov: the photo card is smaller, ALWAYS hangs straight below the light (the string just gets shorter near the captions) and sways a little */
  const hang = Math.max(95, Math.min(210, 1330 - my)) + 5 * Math.sin(t * 5.2), sway = 0.09 * Math.sin(t * 2.6), px = mx + Math.sin(sway) * hang, py = my + Math.cos(sway) * hang, o = clamp01(t / 0.4), deg = -sway * 57.3, co = 1 - clamp01(zm * 1.6);
  return (<AbsoluteFill style={{ backgroundColor: '#04061a' }}>
    <Sequence from={-Math.round(T0 * 30)}><Planet /></Sequence>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}><defs><radialGradient id="hg"><stop offset="0" stopColor="#ffffff" stopOpacity={0.95} /><stop offset="0.35" stopColor="#ffe27a" stopOpacity={0.8} /><stop offset="1" stopColor="#ffd23a" stopOpacity={0} /></radialGradient></defs>
      {mf && <g opacity={o}><g transform={`translate(${mx} ${my})`}><circle r={(refLook ? 26 : 46) * (1 + 3.2 * zm)} fill="url(#hg)" /><circle r={refLook ? 7 : 9} fill="#fff" /></g>
        <line x1={mx} y1={my} x2={px} y2={py} stroke="#ffc94a" strokeWidth={3} opacity={co} />
        <g opacity={co} transform={`translate(${px} ${py}) rotate(${deg})`} style={{ filter: 'drop-shadow(0 8px 16px rgba(0,0,0,.6)) drop-shadow(0 0 14px rgba(255,201,74,.55))' }}><rect x={-62} y={-62} width={124} height={124} rx={14} fill="#0b1230" stroke="#ffc94a" strokeWidth={4} /><svg x={-56} y={-56} width={112} height={112} viewBox="0 0 190 190"><clipPath id="hpc"><rect x={0} y={0} width={190} height={190} rx={12} /></clipPath><g clipPath="url(#hpc)"><DogBetter /></g></svg></g></g>}
    </svg>
  </AbsoluteFill>);
};
