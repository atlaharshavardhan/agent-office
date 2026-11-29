import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { lerp, easeInOut, clamp01, hash } from '../lib/anim';
import { Sequence } from 'remotion';
import { FONT } from '../lib/palette';
import { Vert } from './frame';
import { Seabed, SeabedRepeater } from './Seabed';
import { Planet, ov, project, ll, R, MAIN, ALT } from './Planet';
import { Sat } from './Hook';
import { DogBetter } from './DogBetter';
import { Charminar, PaperPhoto } from './Story';
import { routeAt, LL, LONDON as LONDON_LL } from '../tail/Globe';
import { prog, easeOut } from '../lib/anim';

/* Part 2 final cut: the existing sea clips with a millisecond counter (top right) that keeps counting up, 12 -> 34 -> 47 -> 65 ms over the cable's trip. */
/* the readout: big ms counter, then how far the photo has gone (about 13,000 km of cable in 65 ms) and how fast: light in glass, 200,000 km/s */
export const KM_TOTAL = 13000;
export const SpeedReadout: React.FC<{ ms: number; style?: React.CSSProperties }> = ({ ms, style }) => {
  const km = Math.round(((ms / 65) * KM_TOTAL) / 100) * 100;
  return (<div style={{ position: 'absolute', right: 70, top: 290, textAlign: 'right', textShadow: '0 0 28px rgba(255,200,110,.85), 0 4px 14px rgba(0,0,0,.75)', ...style }}>
    <div><span style={{ font: `800 104px/1 ${FONT.mono}`, color: '#ffe3a0', letterSpacing: '0.02em' }}>{String(ms).padStart(3, '0')}</span><span style={{ font: `800 40px/1 ${FONT.mono}`, color: '#fff', marginLeft: 10 }}>ms</span></div>
    <div style={{ marginTop: 12, font: `800 38px/1 ${FONT.mono}`, color: '#fff' }}>{km.toLocaleString('en-US')}<span style={{ fontSize: 26, color: '#ffd38a' }}> km travelled</span></div>
    <div style={{ marginTop: 10, font: `800 34px/1 ${FONT.mono}`, color: '#9fe9ff' }}>200,000<span style={{ fontSize: 24, color: '#cfe9ff' }}> km/s</span></div>
    <div style={{ marginTop: 8, font: `600 21px/1 ${FONT.ui}`, color: '#cdbfdc' }}>light in glass</div>
  </div>);
};
const Hud: React.FC<{ from: number; to: number; start: number; frames: number }> = ({ from, to, start, frames }) => {
  const f = useCurrentFrame(), v = Math.round(lerp(from, to, easeInOut(clamp01((f - start) / frames))));
  return <SpeedReadout ms={v} />;
};
export const SeabedMs: React.FC = () => (<AbsoluteFill><Vert><Seabed /></Vert><Hud from={12} to={34} start={0} frames={90} /></AbsoluteFill>);
export const RepeaterMs: React.FC = () => (<AbsoluteFill><Vert><SeabedRepeater /></Vert><Hud from={34} to={47} start={0} frames={72} /></AbsoluteFill>);
export const PlanetMs: React.FC = () => (<AbsoluteFill><Vert><Planet /></Vert><Hud from={47} to={65} start={90} frames={120} /></AbsoluteFill>);

/* the sea-floor shot for the hook: only speed. No place names; the ms counter, speed streaks flying out of the horizon, and bright light pulses racing along the cable towards us. */
const CABLE: [number, number][] = [[566, 908], [545, 975], [500, 1040], [420, 1120], [300, 1230], [150, 1370], [0, 1560]];
const cableAt = (u: number): [number, number] => { const k = clamp01(u) * (CABLE.length - 1), i = Math.min(CABLE.length - 2, Math.floor(k)), a = CABLE[i], b = CABLE[i + 1], fr = k - i; return [lerp(a[0], b[0], fr), lerp(a[1], b[1], fr)]; };
export const SeabedFast: React.FC = () => {
  const f = useCurrentFrame();
  return (<AbsoluteFill>
    <Vert><Seabed bare /></Vert>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
      <defs><filter id="sg"><feGaussianBlur stdDeviation="5" /></filter><radialGradient id="vp"><stop offset="0" stopColor="#ffe3a0" stopOpacity={0.55} /><stop offset="1" stopColor="#ffb454" stopOpacity={0} /></radialGradient></defs>
      <ellipse cx={566} cy={908} rx={260} ry={60} fill="url(#vp)" />
      {Array.from({ length: 6 }).map((_, i) => { const u = (f * 0.032 + i / 6) % 1, u1 = Math.min(1, u + 0.07 + u * 0.05), a = cableAt(u), b = cableAt(u1), w = 3 + u * 14;
        return <g key={i} opacity={Math.sin(Math.PI * Math.min(1, u * 1.1))}><line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="#ffb454" strokeWidth={w * 2.4} strokeLinecap="round" opacity={0.5} filter="url(#sg)" /><line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="#fff6dc" strokeWidth={w} strokeLinecap="round" /></g>; })}
    </svg>
    <Hud from={1} to={53} start={36} frames={51} />
  </AbsoluteFill>);
};

/* the sea-floor shot for the 10 s hook: only the natural light of the scene (the bright flare racing along the cable) and the speed readout. No streak lines, no extra dashes. */
export const SeabedLight: React.FC<{ from?: number; to?: number; start?: number; frames?: number }> = ({ from = 18, to = 53, start = 85, frames = 90 }) => (<AbsoluteFill><Vert><Seabed bare /></Vert><Hud from={from} to={to} start={start} frames={frames} /></AbsoluteFill>);

/* the satellite question on the globe (12 s hook, shot 4, 2 s): a satellite flies in with a ? and the words "A satellite?", a red cross crosses it out ("Almost never"),
   the cables are lit, and the photo (the dog) flies the last stretch of the route and lands on London. ms counter 53 to 65. */
export const GlobeSat: React.FC = () => {
  const f = useCurrentFrame(), t = f / 30, T0 = 300 / 30;
  ov.lon = () => 40; ov.show = () => 1; ov.pins = 0;
  const q = prog(f, 0.1, 0.55, easeOut), no = prog(f, 0.9, 1.2, easeOut), satIn = prog(f, 0, 0.65, easeOut);
  const u = 0.78 + 0.22 * easeInOut(clamp01((t - 0.75) / 1.0)), pt = T0 + t, arrived = prog(f, 1.8, 2.0, easeOut);
  const [x, y, front] = project(pt, ll(routeAt(MAIN, u) as unknown as LL, R * 1.012));
  const sx = lerp(1010, 800, satIn), sy = lerp(470, 560, satIn) + Math.sin(t * 2) * 5;
  const ms = Math.round(lerp(53, 65, easeInOut(clamp01((t - 0.75) / 1.0))));
  const chip = (txt: string, o: number, col: string) => <div style={{ position: 'absolute', left: 0, right: 0, top: 236, display: 'flex', justifyContent: 'center', opacity: o }}><div style={{ padding: '14px 34px', borderRadius: 32, background: 'rgba(10,14,36,.9)', border: `3px solid ${col}`, font: `800 42px/1 ${FONT.ui}`, color: '#fff', whiteSpace: 'nowrap' }}>{txt}</div></div>;
  return (<AbsoluteFill style={{ backgroundColor: '#14091c' }}>
    <Sequence from={-300}><Planet /></Sequence>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
      <defs><radialGradient id="gs"><stop offset="0" stopColor="#ffe3a0" stopOpacity={0.9} /><stop offset="1" stopColor="#ffb454" stopOpacity={0} /></radialGradient></defs>
      <g opacity={satIn * (1 - no * 0.6)}><Sat x={sx} y={sy} s={1.0} rot={-18} /></g>
      <g opacity={q * (1 - no)} transform={`translate(${sx - 140} ${sy - 80})`}><circle r={44} fill="#ffd38a" /><text y={19} textAnchor="middle" fill="#07102c" style={{ font: `900 60px ${FONT.ui}` }}>?</text></g>
      <g opacity={no}><line x1={sx - 125} y1={sy - 85} x2={sx + 125} y2={sy + 85} stroke="#ff5a5a" strokeWidth={15} strokeLinecap="round" /><line x1={sx + 125} y1={sy - 85} x2={sx - 125} y2={sy + 85} stroke="#ff5a5a" strokeWidth={15} strokeLinecap="round" /></g>
      {front && <g transform={`translate(${x} ${y})`}><circle r={100} fill="url(#gs)" /><rect x={-46} y={-46} width={92} height={92} rx={12} fill="#fff" stroke="#ffb454" strokeWidth={5} /><svg x={-40} y={-40} width={80} height={80} viewBox="0 0 190 190"><Charminar /></svg></g>}
      {arrived > 0 && (() => { const [lx, ly] = project(pt, ll(LONDON_LL, R * 1.012)); return [0, 1].map((i) => { const p = clamp01((arrived - i * 0.25) / 0.75); return p > 0 ? <circle key={i} cx={lx} cy={ly} r={14 + p * 70} fill="none" stroke="#fff3c8" strokeWidth={6 * (1 - p)} opacity={0.9 * (1 - p)} /> : null; }); })()}
    </svg>
    {chip('A satellite?', q * (1 - no), '#ffd38a')}{chip('Almost never', no, '#ff7a7a')}
    <SpeedReadout ms={ms} />
  </AbsoluteFill>);
};
export const SeabedLight12: React.FC = () => <SeabedLight from={27} to={53} start={85} frames={45} />;

/* shot 2 of the 12 s hook: the globe with the satellite question FIRST. The photo has just landed on the Hyderabad pin and starts along the cable (0 to 11 ms), a satellite flies in with "?", a red cross, "No". */
export const GlobeSatStart: React.FC<{ cross?: boolean; span?: number }> = ({ cross = true, span }) => {
  const f = useCurrentFrame(), t = f / 30, T0 = 300 / 30;
  ov.lon = () => 40; ov.show = () => 1; ov.pins = 0; ov.thin = true;
  ov.u = span ? (tt: number) => easeInOut(clamp01((tt - 10 - 0.2) / span)) : cross ? null : (tt: number) => 0.55 * easeInOut(clamp01((tt - 10 - 0.1) / 1.9));      // Harsh: the amber line is drawn live, with the photo at its tip
  const q = prog(f, 0.05, 0.4, easeOut), no = cross ? prog(f, 0.95, 1.25, easeOut) : 0, satIn = prog(f, 0, 0.5, easeOut), land = prog(f, 0, 0.25, easeOut);
  const u = span ? easeInOut(clamp01((t - 0.2) / span)) : cross ? 0.15 * easeInOut(clamp01((t - 0.3) / 1.6)) : 0.55 * easeInOut(clamp01((t - 0.1) / 1.9)), pt = T0 + t;   // (with cross=false the satellite stays with its question mark)
  const [x, y, front] = project(pt, ll(routeAt(MAIN, u) as unknown as LL, R * 1.012));
  const sx = lerp(-160, 390, satIn) + Math.sin(t * 1.7) * 9, sy = 452 + Math.sin(t * 2.2) * 8, ms = Math.round(cross ? 11 * easeInOut(clamp01((t - 0.3) / 1.6)) : 65 * u);
  const chip = (txt: string, o: number, col: string) => <div style={{ position: 'absolute', left: 0, right: 0, top: 236, display: 'flex', justifyContent: 'center', opacity: o }}><div style={{ padding: '14px 34px', borderRadius: 32, background: 'rgba(10,14,36,.9)', border: `3px solid ${col}`, font: `800 42px/1 ${FONT.ui}`, color: '#fff', whiteSpace: 'nowrap' }}>{txt}</div></div>;
  return (<AbsoluteFill style={{ backgroundColor: '#14091c' }}>
    <Sequence from={-300}><Planet /></Sequence>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
      <defs><radialGradient id="gs2"><stop offset="0" stopColor="#ffe3a0" stopOpacity={0.9} /><stop offset="1" stopColor="#ffb454" stopOpacity={0} /></radialGradient></defs>
      <g opacity={satIn * (1 - no * 0.6)}><Sat x={sx} y={sy} s={1.0} rot={-14 + Math.sin(t * 1.9) * 3} /></g>
      <g opacity={q * (1 - no)} transform={`translate(${sx - 150} ${sy - 12})`}><circle r={42} fill="#ffd38a" /><text y={18} textAnchor="middle" fill="#07102c" style={{ font: `900 58px ${FONT.ui}` }}>?</text></g>
      {/* dots only from the satellite towards the Earth */}
      <g opacity={q}>{Array.from({ length: 7 }).map((_, i) => { const ph = ((i / 7) + t * 0.9) % 1, x = lerp(sx + 4, sx - 14, ph), y = lerp(sy + 44, 592, ph); return <circle key={i} cx={x} cy={y} r={4 + 3 * ph} fill="#ffd38a" opacity={Math.sin(Math.PI * ph) * 0.95} />; })}</g>
      <g opacity={no}><line x1={sx - 130} y1={sy - 90} x2={sx + 130} y2={sy + 90} stroke="#ff5a5a" strokeWidth={16} strokeLinecap="round" /><line x1={sx + 130} y1={sy - 90} x2={sx - 130} y2={sy + 90} stroke="#ff5a5a" strokeWidth={16} strokeLinecap="round" /></g>
      {front && <g transform={`translate(${x} ${y})`} opacity={land}><circle r={100} fill="url(#gs2)" /><rect x={-46} y={-46} width={92} height={92} rx={12} fill="#fff" stroke="#ffb454" strokeWidth={5} /><svg x={-40} y={-40} width={80} height={80} viewBox="0 0 190 190"><Charminar /></svg></g>}
    </svg>
    {chip('A satellite?', q * (1 - no), '#ffd38a')}{chip('No', no, '#ff7a7a')}
    <SpeedReadout ms={ms} style={{ top: 330 }} />
  </AbsoluteFill>);
};
export const SeabedLight12b: React.FC = () => <SeabedLight from={11} to={53} start={85} frames={60} />;

export const GlobeSatQ: React.FC = () => <GlobeSatStart cross={false} />;
export const GlobeHook: React.FC = () => <GlobeSatStart cross={false} span={3.6} />;     // hook v10: the line is drawn all the way, Hyderabad to London, with the photo at its tip
export const SeabedLight12c: React.FC = () => <SeabedLight from={11} to={65} start={85} frames={120} />;

/* Part 2: the whole route on the globe (Harsh's reference): a dense web of cable arcs, our route drawn live in bright yellow, the photo at its tip, big words, the ms counter. 9:16. */
export const GLOBE_ROUTE_FRAMES = 270;
export const GlobeRoute: React.FC = () => {
  const f = useCurrentFrame(), t = f / 30, T0 = 7.0, tt = T0 + t, drawn = easeInOut(clamp01((t - 0.8) / 6.4));
  ov.lon = (x: number) => 72 - 66 * easeInOut(clamp01((x - T0 - 0.6) / 7.5)); ov.show = () => 1; ov.pins = 0; ov.thin = true; ov.dense = true; ov.u = (x: number) => easeInOut(clamp01((x - T0 - 0.8) / 6.4));
  const [x, y, front] = project(tt, ll(routeAt(MAIN, drawn) as unknown as LL, R * 1.012)), ms = Math.round(lerp(50, 60, easeInOut(clamp01((t - 0.5) / 6.6)))), op = easeOut(clamp01(t / 0.6));
  return (<AbsoluteFill style={{ backgroundColor: '#04061a' }}>
    <Sequence from={-Math.round(T0 * 30)}><Planet /></Sequence>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}><defs><radialGradient id="gr2"><stop offset="0" stopColor="#ffffff" stopOpacity={0.95} /><stop offset="0.35" stopColor="#ffe27a" stopOpacity={0.8} /><stop offset="1" stopColor="#ffd23a" stopOpacity={0} /></radialGradient></defs>
      {front && <g transform={`translate(${x} ${y})`} opacity={op}><circle r={26} fill="url(#gr2)" /><circle r={7} fill="#fff" /></g>}</svg>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 560, background: 'linear-gradient(#04061a 45%, rgba(4,6,26,0))', opacity: op }} />
    <div style={{ position: 'absolute', left: 0, right: 0, top: 270, textAlign: 'center', opacity: op, textShadow: '0 6px 14px rgba(0,0,0,.7)' }}><div style={{ font: `900 100px/1.05 ${FONT.ui}`, color: '#fff' }}>Almost all data</div><div style={{ font: `800 60px/1.2 ${FONT.ui}`, color: '#7fd4ff' }}>travels in cables</div></div>
    
  </AbsoluteFill>);
};

/* Part 2: a ship's anchor cuts the cable in the Red Sea; there are many cables, so the light goes another way round Africa and still reaches London. 9:16. */
export const GLOBE_CUT_FRAMES = 360;
const sm2 = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); }, lp = lerp;
/* v6 narration: the clip is slowed before the cut so the anchor lands on the words 'ship's anchor cuts one' (new time -> old time) */
const warp = (x: number) => (x < 6.7 ? (x / 6.7) * 3.4 : x < 10.6 ? 3.4 + ((x - 6.7) / 3.9) * 6.8 : 10.2 + (x - 10.6));
export const GlobeCut: React.FC<{ real?: boolean; sat?: boolean }> = ({ real = false, sat = false }) => {
  const f = useCurrentFrame(), tr = f / 30, W = warp, t = W(tr), T0 = 7.0, tt = T0 + tr, UC = 0.36, TC = 3.4, d1 = easeInOut(clamp01((t - 0.6) / (TC - 0.6))) * UC, ua = easeInOut(clamp01((t - 5.0) / 5.2));
  ov.lon = (x: number) => { const q = W(x - T0); return q < 3.4 ? lerp(72, 42, easeInOut(clamp01(q / 3.4))) : lerp(42, 12, easeInOut(clamp01((q - 3.4) / 7))); };
  ov.show = () => 1; ov.pins = 0; ov.thin = true; ov.dense = true; ov.real = real; ov.sat = sat; ov.blue = false; ov.ref = true; ov.u = (x: number) => { const q = W(x - T0); return easeInOut(clamp01((q - 0.6) / (TC - 0.6))) * UC; }; ov.alt = (x: number) => easeInOut(clamp01((W(x - T0) - 5.0) / 5.2)); ov.cut = (x: number) => (W(x - T0) >= TC ? 1 : 0); ov.web = (x: number) => easeInOut(clamp01((x - T0 - 0.5) / 2.2)); ov.dy = -230;   /* 29 Nov: the whole globe sits higher, so the photo card stays clear of the captions */
  const [cx, cy, cfront] = project(tt, ll(routeAt(MAIN, UC) as unknown as LL, R * 1.012)), [ax, ay, afront] = project(tt, ll(routeAt(ALT, ua) as unknown as LL, R * 1.012));
  const cut = easeOut(clamp01((t - TC) / 0.35)), drop = easeOut(clamp01((t - (TC - 0.7)) / 0.7)), blink = 0.5 + 0.5 * Math.sin(t * 10), ms = Math.round(lerp(50, 52, d1 / UC) + 8 * ua), op = easeOut(clamp01(t / 0.6));
  const c1 = easeOut(clamp01((t - 0.3) / 0.5)) * (1 - easeOut(clamp01((t - 3.0) / 0.4))), c2 = easeOut(clamp01((t - 3.4) / 0.5)) * (1 - easeOut(clamp01((t - 5.2) / 0.4))), c3 = easeOut(clamp01((t - 5.3) / 0.5)) * (1 - easeOut(clamp01((t - 10.0) / 0.4))), c4 = easeOut(clamp01((t - 10.2) / 0.5));
  const cap = (txt: string, a: number, col = '#7fd4ff') => <div style={{ position: 'absolute', left: 0, right: 0, top: 290, textAlign: 'center', opacity: a, textShadow: '0 6px 14px rgba(0,0,0,.7)', font: `900 78px/1.1 ${FONT.ui}`, color: col, padding: '0 50px' }}>{txt}</div>;
  return (<AbsoluteFill style={{ backgroundColor: '#04061a' }}>
    <Sequence from={-Math.round(T0 * 30)}><Planet /></Sequence>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}><defs><radialGradient id="gc2"><stop offset="0" stopColor="#ffffff" stopOpacity={0.95} /><stop offset="0.35" stopColor="#ffe27a" stopOpacity={0.8} /><stop offset="1" stopColor="#ffd23a" stopOpacity={0} /></radialGradient><radialGradient id="gcr"><stop offset="0" stopColor="#8a1c34" stopOpacity={0.95} /><stop offset="1" stopColor="#8a1c34" stopOpacity={0} /></radialGradient></defs>
      {cfront && t >= TC - 0.7 && <g transform={`translate(${cx} ${cy})`}>
        {/* the anchor: a solid steel anchor on its chain, dropping from above, swinging a little, then resting on the cable */}
        <g transform={`translate(0 ${-58 - (1 - drop) * 560}) rotate(${Math.sin(t * 3.2) * 7 * (1 - cut)}) scale(0.92)`} opacity={sm2(drop * 3)} style={{ filter: 'drop-shadow(0 6px 10px rgba(0,0,0,.7))' }}>
          <defs><linearGradient id="anG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#f4f8ff" /><stop offset="0.5" stopColor="#aab8d8" /><stop offset="1" stopColor="#5f6e94" /></linearGradient></defs>
          {Array.from({ length: 9 }).map((_, q) => <ellipse key={q} cx={0} cy={-104 - q * 26} rx={q % 2 ? 5 : 9} ry={13} fill="none" stroke="#9fb0d6" strokeWidth={5} opacity={0.9} />)}
          <circle cy={-78} r={13} fill="none" stroke="url(#anG)" strokeWidth={8} />
          <rect x={-6} y={-66} width={12} height={112} rx={5} fill="url(#anG)" /><rect x={-30} y={-48} width={60} height={11} rx={5.5} fill="url(#anG)" />
          <path d="M -50 8 Q -46 50 0 56 Q 46 50 50 8 L 38 14 Q 34 40 0 44 Q -34 40 -38 14 Z" fill="url(#anG)" />
          <path d="M -50 8 L -66 16 L -44 -8 Z" fill="url(#anG)" /><path d="M 50 8 L 66 16 L 44 -8 Z" fill="url(#anG)" /><circle cy={50} r={8} fill="url(#anG)" /></g>
        {/* the cut: a red flash, sparks flying off, then a small red glow that keeps pulsing on the break */}
        <g opacity={cut}><circle r={36 + 150 * (1 - cut)} fill="url(#gcr)" opacity={0.9} />
          {(() => { const e = Math.max(0, t - TC), k = Math.min(1, e / 0.7); return k < 1 ? Array.from({ length: 12 }).map((_, q) => { const a = (q / 12) * 6.283 + hash(q) * 0.5, r0 = 16 + 90 * k, r1 = r0 + 26 * (1 - k); return <line key={q} x1={Math.cos(a) * r0} y1={Math.sin(a) * r0} x2={Math.cos(a) * r1} y2={Math.sin(a) * r1} stroke={q % 2 ? '#ffd7a8' : '#ff6a5a'} strokeWidth={4} strokeLinecap="round" opacity={1 - k} />; }) : null; })()}
          <circle r={12 + 4 * Math.sin(t * 9)} fill="#ff4a56" opacity={0.85} /><circle r={5} fill="#fff" /></g></g>}
</svg>
    {(() => { const [mx, my, mf] = project(tt, ll(routeAt(MAIN, d1) as unknown as LL, R * 1.012)); const mo = easeOut(clamp01((t - 0.7) / 0.4)) * (1 - easeOut(clamp01((t - TC) / 0.25))), ao = easeOut(clamp01((t - 5.0) / 0.4));
      const one = (px: number, py: number, o: number, k: string) => { if (o <= 0.01) return null; const hang = Math.max(95, Math.min(210, 1330 - py)) + 5 * Math.sin(t * 5.2), sway = 0.09 * Math.sin(t * 2.6), cx2 = px + Math.sin(sway) * hang, cy2 = py + Math.cos(sway) * hang;   /* smaller card, always straight below, swaying (Harsh 29 Nov) */
        return <g key={k} opacity={o}><line x1={px} y1={py} x2={cx2} y2={cy2} stroke="#ffc94a" strokeWidth={3} />
          <g transform={`translate(${cx2} ${cy2}) rotate(${-sway * 57.3})`} style={{ filter: 'drop-shadow(0 8px 16px rgba(0,0,0,.6)) drop-shadow(0 0 14px rgba(255,201,74,.55))' }}><rect x={-62} y={-62} width={124} height={124} rx={14} fill="#0b1230" stroke="#ffc94a" strokeWidth={4} /><svg x={-56} y={-56} width={112} height={112} viewBox="0 0 190 190"><clipPath id="phc"><rect x={0} y={0} width={190} height={190} rx={12} /></clipPath><g clipPath="url(#phc)"><DogBetter /></g></svg></g></g>; };
      return <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>{mf && one(mx, my, mo, 'm')}{afront && one(ax, ay, ao, 'a')}</svg>; })()}
    <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 560, background: 'linear-gradient(#04061a 45%, rgba(4,6,26,0))', opacity: op }} />
    
  </AbsoluteFill>);
};

/* Harsh's reference: the light tunnel (radial streaks) with a glowing core; used for "into the cable" and for the dive under the sea */
const TITLE = (t1: string, t2: string, o: number) => <div style={{ position: 'absolute', left: 0, right: 0, top: 440, textAlign: 'center', opacity: o, padding: '0 40px' }}><div style={{ font: `900 118px/1.02 ${FONT.ui}`, color: '#ffc61a', textTransform: 'uppercase', letterSpacing: '-0.01em', textShadow: '0 0 34px rgba(255,190,40,.55), 0 6px 12px rgba(0,0,0,.6)' }}>{t1}</div><div style={{ font: `800 56px/1.2 ${FONT.ui}`, color: '#fff', marginTop: 18, textShadow: '0 0 24px rgba(160,200,255,.7), 0 4px 10px rgba(0,0,0,.6)' }}>{t2}</div></div>;
export const TUNNEL_FRAMES = 90;
export const LightTunnel: React.FC<{ title?: boolean; label?: string; sub?: string; ms?: string; col?: boolean }> = ({ title, label, sub, ms = '009' }) => { const t = useCurrentFrame() / 30;
  return (<AbsoluteFill style={{ background: '#03051a' }}>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}><defs><radialGradient id="tnb" cx="50%" cy="52%" r="62%"><stop offset="0" stopColor="#1a2466" /><stop offset="0.55" stopColor="#0a1040" /><stop offset="1" stopColor="#02030f" /></radialGradient><radialGradient id="tnw" cx="50%" cy="50%" r="50%"><stop offset="0.7" stopColor="#9fb6e8" stopOpacity={0} /><stop offset="0.86" stopColor="#9fb6e8" stopOpacity={0.16} /><stop offset="1" stopColor="#9fb6e8" stopOpacity={0} /></radialGradient><radialGradient id="tnc"><stop offset="0" stopColor="#fff6dc" /><stop offset="0.35" stopColor="#ffc860" /><stop offset="1" stopColor="#a8741a" stopOpacity={0} /></radialGradient></defs>
      <rect width={1080} height={1920} fill="url(#tnb)" /><ellipse cx={540} cy={990} rx={560} ry={640} fill="url(#tnw)" />
      {Array.from({ length: 340 }).map((_, k) => { const a = hash(k) * 6.283, sp = 0.35 + hash(k + 3) * 0.9, ph = (hash(k + 5) + t * sp * 0.55) % 1, r0 = 40 + Math.pow(ph, 1.9) * 1100, len = 120 + Math.pow(ph, 1.25) * 900, col = hash(k + 7) > 0.45 ? '#ffc060' : hash(k + 8) > 0.5 ? '#8fb4ff' : '#dfe8ff', o = Math.sin(Math.PI * Math.min(1, ph * 1.05)) * (0.45 + 0.5 * hash(k + 2));
        return <line key={k} x1={540 + Math.cos(a) * r0} y1={990 + Math.sin(a) * r0 * 1.12} x2={540 + Math.cos(a) * (r0 + len)} y2={990 + Math.sin(a) * (r0 + len) * 1.12} stroke={col} strokeWidth={1.4 + ph * 4.2} strokeLinecap="round" opacity={o} />; })}
      <circle cx={540} cy={990} r={118} fill="none" stroke="#fff" strokeWidth={2} opacity={0.45} /><circle cx={540} cy={990} r={80} fill="url(#tnc)" /><circle cx={540} cy={990} r={26} fill="#fff6e0" /></svg>
    {title && TITLE('The photo you just sent', 'is 3,000 m under the Arabian Sea right now', 1)}
    {label && <div style={{ position: 'absolute', left: 60, top: 1230, font: `800 56px/1.05 ${FONT.ui}`, color: '#fff', textShadow: '0 0 20px rgba(120,170,255,.7)' }}>{label}<div style={{ font: `700 34px ${FONT.ui}`, color: '#7fd4ff' }}>{sub}</div></div>}
    {title && <div style={{ position: 'absolute', left: 0, right: 0, top: 1400, textAlign: 'center', font: `800 58px ${FONT.ui}`, color: '#fff', textShadow: '0 4px 12px rgba(0,0,0,.7)' }}>Right now <span style={{ color: '#ffc61a' }}>3,000 meters</span></div>}
    
  </AbsoluteFill>); };
export const TunnelCable: React.FC = () => <LightTunnel />;
export const TunnelDive: React.FC = () => <LightTunnel title label="Arabian Sea" sub="depth 410 m" ms="018" />;
/* the globe in the reference's style: low over the Arabian Sea, real-looking Earth, big gold title, route drawn in yellow with the thin blue rest */
export const GLOBE_REF_FRAMES = 150;
export const GlobeRef: React.FC = () => { const f = useCurrentFrame(), t = f / 30, T0 = 4.3, tt = T0 + t * 0.8;
  ov.lon = (x: number) => 64 - 14 * clamp01((x - T0) / 4); ov.show = () => 1; ov.pins = 0; ov.thin = true; ov.dense = true; ov.real = false; ov.dy = 260; ov.u = (x: number) => 0.06 + 0.34 * easeInOut(clamp01((x - T0) / 4));
  return (<AbsoluteFill style={{ backgroundColor: '#02030f' }}>
    <Sequence from={-Math.round(T0 * 30)}><Planet /></Sequence>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 900, background: 'linear-gradient(#02030f 40%, rgba(2,3,15,0))' }} />
    {TITLE('The photo you just sent', 'is 3,000 m under the Arabian Sea right now', 1)}
    <div style={{ position: 'absolute', left: 0, right: 0, top: 1760, textAlign: 'center', font: `800 58px ${FONT.ui}`, color: '#fff', textShadow: '0 4px 12px rgba(0,0,0,.7)' }}>Right now <span style={{ color: '#ffc61a' }}>3,000 meters</span></div>
    
  </AbsoluteFill>); };
