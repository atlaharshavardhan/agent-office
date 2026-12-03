// Stick-figure doodle style for "How You'd Invent a Flashlight": round white head, bold brows, stick limbs.
// Original characters: the student (yellow hoodie, hair tuft) and the friend (red jacket, earbuds, backpack).
import React from 'react';
import { AbsoluteFill } from 'remotion';

type Pt = [number, number];
const INK = '#111114', HEAD = '#f3f2ed';
const W = 1080, H = 1920;
const ik = (a: Pt, t: Pt, l1: number, l2: number, bend: 1 | -1): Pt => {
  const dx = t[0] - a[0], dy = t[1] - a[1], d = Math.max(1, Math.min(Math.hypot(dx, dy), l1 + l2 - 0.5));
  const A = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  const b = Math.atan2(dy, dx) + bend * A;
  return [a[0] + Math.cos(b) * l1, a[1] + Math.sin(b) * l1];
};
const rot = (p: Pt, deg: number): Pt => { const r = (deg * Math.PI) / 180; return [p[0] * Math.cos(r) - p[1] * Math.sin(r), p[0] * Math.sin(r) + p[1] * Math.cos(r)]; };

export type Expr = 'angry' | 'strain' | 'shock' | 'shout' | 'smug' | 'idea' | 'calm' | 'worried';
type GuyP = {
  x: number; y: number; s?: number; flip?: boolean; lean?: number; tilt?: number;
  top: string; topSh: string; hair?: boolean; bulky?: boolean; hood?: boolean; grip?: boolean; bud?: boolean; pack?: boolean;
  expr: Expr; look?: Pt; hands: [Pt, Pt]; feet?: [Pt, Pt]; elbow?: [1 | -1, 1 | -1];
  held?: React.ReactNode; heldFar?: React.ReactNode;
};
// world point -> a guy's local frame (feet at 0,0; x = the way he faces; y up is negative)
export const loc = (g: { x: number; y: number; s?: number; flip?: boolean }, wx: number, wy: number): Pt => [(g.flip ? g.x - wx : wx - g.x) / (g.s ?? 1), (wy - g.y) / (g.s ?? 1)];

const BROWS: Record<Expr, [number, number, number, number, number, number, number, number]> = {
  angry: [-24, -28, 20, -8, -20, -8, 26, -30], strain: [-24, -26, 20, -6, -20, -6, 26, -28], shout: [-24, -30, 20, -12, -20, -12, 26, -32],
  shock: [-22, -42, 18, -48, -18, -48, 24, -42], idea: [-22, -40, 18, -46, -18, -46, 24, -40], worried: [-22, -20, 18, -38, -18, -38, 24, -20],
  smug: [-22, -12, 18, -10, -18, -40, 24, -48], calm: [-22, -34, 18, -36, -18, -36, 24, -34],
};
const Face: React.FC<{ expr: Expr; look: Pt }> = ({ expr, look }) => {
  const fx = 22, b = BROWS[expr];
  const big = expr === 'shock' || expr === 'idea' ? 1.15 : 1;
  const eye = (cx: number, k: number, bi: number) => {
    const [x1, y1, x2, y2] = [cx + b[bi], -6 + b[bi + 1], cx + b[bi + 2], -6 + b[bi + 3]];
    return (
      <g>
        {expr === 'calm'
          ? <path d={`M ${cx - 18 * k} -4 Q ${cx} 12 ${cx + 18 * k} -4`} fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" />
          : <>
            <ellipse cx={cx} cy={-6} rx={20 * k * big} ry={24 * big} fill="#fff" stroke={INK} strokeWidth={5} />
            <circle cx={cx + look[0] * 9 * k} cy={-6 + look[1] * 11} r={9.5} fill={INK} />
            <polygon points={`${x1},${y1} ${x2},${y2} ${x2},${y2 - 34} ${x1},${y1 - 34}`} fill={HEAD} />
          </>}
        <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={INK} strokeWidth={10} strokeLinecap="round" />
      </g>
    );
  };
  return (
    <g>
      {eye(fx - 30, 0.86, 0)}{eye(fx + 34, 1, 4)}
      {(expr === 'angry' || expr === 'strain' || expr === 'shout') && <path d={`M ${fx - 2} -34 l 4 10 M ${fx + 8} -36 l 2 10`} stroke={INK} strokeWidth={4} strokeLinecap="round" />}
      {expr === 'angry' && <path d={`M ${fx - 20} 54 Q ${fx + 6} 36 ${fx + 32} 50`} fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" />}
      {expr === 'strain' && <g><rect x={fx - 24} y={38} width={56} height={24} rx={8} fill="#fff" stroke={INK} strokeWidth={5} />{[-8, 6, 20].map((d) => <line key={d} x1={fx + d - 2} y1={40} x2={fx + d - 2} y2={60} stroke={INK} strokeWidth={3} />)}</g>}
      {expr === 'shout' && <g><ellipse cx={fx + 8} cy={54} rx={26} ry={30} fill="#5a1616" stroke={INK} strokeWidth={5} /><ellipse cx={fx + 8} cy={70} rx={14} ry={10} fill="#d86a6a" /></g>}
      {expr === 'shock' && <ellipse cx={fx + 6} cy={52} rx={12} ry={17} fill="#5a1616" stroke={INK} strokeWidth={5} />}
      {expr === 'worried' && <path d={`M ${fx - 20} 50 q 10 -10 20 0 t 20 0`} fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" />}
      {expr === 'smug' && <path d={`M ${fx - 16} 48 Q ${fx + 12} 60 ${fx + 36} 36 m 0 0 q 6 -2 6 -8`} fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" />}
      {expr === 'idea' && <g><path d={`M ${fx - 28} 36 Q ${fx + 4} 42 ${fx + 36} 34 Q ${fx + 6} 84 ${fx - 28} 36 Z`} fill="#5a1616" stroke={INK} strokeWidth={5} strokeLinejoin="round" /><path d={`M ${fx - 20} 41 Q ${fx + 4} 46 ${fx + 28} 39`} stroke="#fff" strokeWidth={7} fill="none" /></g>}
      {expr === 'calm' && <path d={`M ${fx - 14} 46 Q ${fx + 6} 58 ${fx + 26} 44`} fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" />}
    </g>
  );
};

// a gloved cartoon hand: palm, four fingers and a thumb. Points along +x (the forearm comes in from -x).
// grip = fingers curled round something (a wire, a handle); otherwise a loose, slightly open hand.
const Fist: React.FC<{ grip?: boolean }> = ({ grip }) => {
  const st = { fill: '#fff', stroke: INK, strokeWidth: 5, strokeLinejoin: 'round' as const };
  return grip ? (
    <g>
      <path d="M -26 -24 Q -34 0 -26 26 L 8 30 Q 20 4 8 -28 Z" {...st} />
      {[-21, -7, 7, 21].map((y, i) => <path key={i} d={`M 4 ${y - 7} H 26 Q 38 ${y - 7} 38 ${y} Q 38 ${y + 7} 26 ${y + 7} H 4 Q -2 ${y} 4 ${y - 7} Z`} {...st} />)}
      {[-21, -7, 7, 21].map((y, i) => <path key={`k${i}`} d={`M 20 ${y - 6} q 5 6 0 12`} fill="none" stroke={INK} strokeWidth={2.6} />)}
      <path d="M -18 -22 C -12 -44 14 -46 30 -36 C 36 -30 30 -22 22 -24 C 10 -28 0 -24 -6 -14 Z" {...st} />
    </g>
  ) : (
    <g>
      <path d="M -26 -24 Q -34 0 -26 26 L 14 28 Q 24 2 14 -26 Z" {...st} />
      {[[-19, -8, 34], [-6, -2, 40], [8, 4, 38], [21, 10, 30]].map(([y, a, len], i) => <g key={i} transform={`translate(10 ${y}) rotate(${a})`}><path d={`M 0 -7 H ${len} Q ${len + 10} -7 ${len + 10} 0 Q ${len + 10} 7 ${len} 7 H 0 Z`} {...st} /><path d={`M ${len * 0.5} -6 q 4 6 0 12`} fill="none" stroke={INK} strokeWidth={2.4} /></g>)}
      <path d="M -16 -22 C -8 -46 16 -52 26 -44 C 30 -36 22 -32 14 -32 C 6 -30 0 -24 -4 -14 Z" {...st} />
    </g>
  );
};
export const Guy: React.FC<GuyP> = (g) => {
  const s = g.s ?? 1, lean = g.lean ?? 0, look = g.look ?? [0.4, 0.1];
  const hip: Pt = [0, -230];
  const P = (p: Pt): Pt => { const q = rot(p, lean); return [hip[0] + q[0], hip[1] + q[1]]; };
  const shF = P([-30, -186]), shN = P([34, -186]), head = P([16, -296]);
  const feet = g.feet ?? [[-56, 0], [60, 0]];
  const eb = g.elbow ?? [1, 1];
  const arm = (sh: Pt, hand: Pt, bend: 1 | -1, far: boolean, held?: React.ReactNode) => {
    const el = ik(sh, hand, 112, 112, bend), pts = `${sh} ${el} ${hand}`;
    return (
      <g>
        <polyline points={pts} fill="none" stroke={INK} strokeWidth={g.bulky ? 60 : 42} strokeLinecap="round" strokeLinejoin="round" />
        <polyline points={pts} fill="none" stroke={far ? g.topSh : g.top} strokeWidth={g.bulky ? 48 : 30} strokeLinecap="round" strokeLinejoin="round" />
        {g.bulky && (() => { const c: Pt = [el[0] + (hand[0] - el[0]) * 0.8, el[1] + (hand[1] - el[1]) * 0.8]; return <><line x1={c[0]} y1={c[1]} x2={hand[0]} y2={hand[1]} stroke={INK} strokeWidth={62} strokeLinecap="butt" /><line x1={c[0]} y1={c[1]} x2={hand[0]} y2={hand[1]} stroke={g.topSh} strokeWidth={50} strokeLinecap="butt" /><path d={`M ${sh[0] + 6} ${sh[1] + 30} Q ${el[0] - 10} ${el[1] - 16} ${el[0] + 4} ${el[1] + 6}`} fill="none" stroke={g.topSh} strokeWidth={7} strokeLinecap="round" /></>; })()}
        {held && <g transform={`translate(${hand[0]} ${hand[1]})`}>{held}</g>}
        <g transform={`translate(${hand[0]} ${hand[1]}) rotate(${(Math.atan2(hand[1] - el[1], hand[0] - el[0]) * 180) / Math.PI}) scale(${g.bulky ? 1.2 : 0.9})`}><Fist grip={g.grip} /></g>
      </g>
    );
  };
  const leg = (hp: Pt, ft: Pt, far: boolean) => {
    const an: Pt = [ft[0], ft[1] - 16], kn = ik(hp, an, 112, 108, -1);
    return (
      <g>
        <polyline points={`${hp} ${kn} ${an}`} fill="none" stroke={far ? '#2a2a30' : INK} strokeWidth={20} strokeLinecap="round" strokeLinejoin="round" />
        <path d={`M ${ft[0] - 26} ${ft[1] - 34} h 34 q 48 2 52 34 h -86 Z`} fill="#3a3a44" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
        <path d={`M ${ft[0] + 26} ${ft[1] - 22} q 30 4 34 22 h -40 Z`} fill="#fff" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
        <path d={`M ${ft[0] - 28} ${ft[1] - 3} h 90`} stroke="#fff" strokeWidth={9} strokeLinecap="round" />
        <path d={`M ${ft[0] - 6} ${ft[1] - 30} l 14 10 M ${ft[0] + 6} ${ft[1] - 32} l 14 10`} stroke="#fff" strokeWidth={4} strokeLinecap="round" />
      </g>
    );
  };
  return (
    <g transform={`translate(${g.x} ${g.y}) scale(${g.flip ? -s : s} ${s})`}>
      {arm(shF, g.hands[0], eb[0], true, g.heldFar)}
      {leg([hip[0] - 16, hip[1]], feet[0], true)}{leg([hip[0] + 18, hip[1]], feet[1], false)}
      <g transform={`translate(${hip[0]} ${hip[1]}) rotate(${lean})`}>
        {g.pack && <path d="M -56 -196 q -64 6 -62 96 q 2 70 62 74 Z" fill="#26272e" stroke={INK} strokeWidth={6} strokeLinejoin="round" />}
        {g.hair && <path d="M -50 -214 q -6 -44 34 -40 q 30 4 28 34 Z" fill={g.topSh} stroke={INK} strokeWidth={6} strokeLinejoin="round" />}
        {g.hood && <path d="M -64 -196 C -110 -214 -112 -292 -56 -300 C -20 -302 4 -270 0 -226 Z" fill={g.topSh} stroke={INK} strokeWidth={6} strokeLinejoin="round" />}
        <path d={g.bulky ? 'M -66 -206 Q 0 -226 66 -204 C 84 -120 86 -50 78 14 Q 0 30 -78 14 C -88 -60 -84 -130 -66 -206 Z' : 'M -54 -202 Q 0 -218 56 -202 L 66 14 Q 0 28 -64 14 Z'} fill={g.top} stroke={INK} strokeWidth={6} strokeLinejoin="round" />
        {g.bulky && <><path d="M -78 -8 Q 0 8 78 -8 L 78 14 Q 0 30 -78 14 Z" fill={g.topSh} stroke={INK} strokeWidth={5} strokeLinejoin="round" />{[-56, -34, -12, 10, 32, 54].map((x) => <line key={x} x1={x} y1={0} x2={x} y2={20} stroke={INK} strokeWidth={3} />)}<path d="M -40 -150 q 20 30 10 70 M 50 -160 q -14 40 -4 80" fill="none" stroke={g.topSh} strokeWidth={7} strokeLinecap="round" /></>}
        <path d="M -54 -202 L -64 14 Q -44 20 -30 20 L -22 -206 Z" fill={g.topSh} opacity={0.75} />
        {g.hair
          ? <><path d="M -10 -70 h 60 l 6 52 h -72 Z" fill="none" stroke={INK} strokeWidth={4} strokeLinejoin="round" /><path d="M 14 -200 v 56 M 34 -200 v 60" stroke={INK} strokeWidth={4} strokeLinecap="round" /><path d="M -64 0 Q 0 14 66 0" fill="none" stroke={INK} strokeWidth={4} /></>
          : <path d="M 30 -206 L 36 18" stroke={INK} strokeWidth={4} />}
      </g>
      <g transform={`translate(${head[0]} ${head[1]}) rotate(${(g.tilt ?? 0) + lean * 0.5})`}>
        <circle r={92} fill={HEAD} stroke={INK} strokeWidth={7} />
        <path d="M -24 -88 A 92 92 0 0 0 -24 88 A 140 140 0 0 1 -24 -88 Z" fill="#c8c7c2" />
        {g.hair && <path d="M -66 -64 q -4 -40 22 -52 q -4 16 4 22 q 8 -34 38 -34 q -8 16 0 22 q 18 -20 44 -10 q -16 8 -14 22 q 22 -4 36 16 Q 30 -92 -66 -64 Z" fill="#1c1c22" stroke={INK} strokeWidth={5} strokeLinejoin="round" />}
        <clipPath id={`hc-${Math.round(g.x)}-${Math.round(g.y)}`}><circle r={89} /></clipPath>
        <g clipPath={`url(#hc-${Math.round(g.x)}-${Math.round(g.y)})`}><Face expr={g.expr} look={look} /></g>
        {g.bud && <g><circle cx={-58} cy={10} r={13} fill="#fff" stroke={INK} strokeWidth={4} /><rect x={-64} y={16} width={10} height={30} rx={5} fill="#fff" stroke={INK} strokeWidth={4} /></g>}
      </g>
      {arm(shN, g.hands[1], eb[1], false, g.held)}
    </g>
  );
};

// ------------------------------------------------------------------ shared scene bits
const STU = { top: '#f2b014', topSh: '#c8870a', hair: true };
const STU2 = { ...STU, bulky: true, hood: true };
const FRD = { top: '#c8352e', topSh: '#932220', bud: true, pack: true };
const Defs: React.FC = () => (
  <defs>
    <linearGradient id="k-warm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#c99a6a" /><stop offset="1" stopColor="#8d5f3c" /></linearGradient>
    <linearGradient id="k-floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7a4a2a" /><stop offset="1" stopColor="#4a2a16" /></linearGradient>
    <linearGradient id="k-door" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#8a5630" /><stop offset="1" stopColor="#a86a3c" /></linearGradient>
    <linearGradient id="k-night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#0a1030" /><stop offset="1" stopColor="#27376a" /></linearGradient>
    <linearGradient id="k-wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3c4b74" /><stop offset="1" stopColor="#252f50" /></linearGradient>
    <linearGradient id="k-pave" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3a4566" /><stop offset="1" stopColor="#1b2138" /></linearGradient>
    <radialGradient id="k-glow"><stop offset="0" stopColor="#fff3c4" stopOpacity={0.95} /><stop offset="0.35" stopColor="#ffc060" stopOpacity={0.4} /><stop offset="1" stopColor="#ff9a40" stopOpacity={0} /></radialGradient>
    <radialGradient id="k-moon"><stop offset="0" stopColor="#dfe8ff" stopOpacity={0.8} /><stop offset="1" stopColor="#dfe8ff" stopOpacity={0} /></radialGradient>
    <linearGradient id="k-beam" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#ffe9a8" stopOpacity={0.85} /><stop offset="1" stopColor="#ffc060" stopOpacity={0.12} /></linearGradient>
    <filter id="k-blur"><feGaussianBlur stdDeviation="12" /></filter>
  </defs>
);
const Shot: React.FC<{ bg: string; children: React.ReactNode }> = ({ bg, children }) =>
  <AbsoluteFill style={{ background: bg }}><svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}><Defs />{children}</svg></AbsoluteFill>;
const Glow: React.FC<{ x: number; y: number; r: number; o?: number }> = ({ x, y, r, o = 1 }) => <circle cx={x} cy={y} r={r} fill="url(#k-glow)" opacity={o} style={{ mixBlendMode: 'screen' }} />;
const Night: React.FC<{ o?: number }> = ({ o = 0.6 }) => <rect width={W} height={H} fill="#1b2a70" opacity={o} style={{ mixBlendMode: 'multiply' }} />;

const HANDLE: Pt = [330, 1010];
const Room: React.FC<{ lit: boolean }> = ({ lit }) => (
  <g>
    <rect width={W} height={1500} fill="url(#k-warm)" />
    <rect y={1500} width={W} height={420} fill="url(#k-floor)" />
    {[0, 1, 2, 3, 4, 5, 6].map((i) => <line key={i} x1={i * 190 - 40} y1={1500} x2={i * 260 - 300} y2={1920} stroke="#3c2212" strokeWidth={4} />)}
    <rect y={1486} width={W} height={22} fill="#5a361e" />
    <rect x={40} y={380} width={380} height={1120} fill="#5a361e" stroke={INK} strokeWidth={6} />
    <rect x={64} y={404} width={332} height={1096} fill="url(#k-door)" stroke={INK} strokeWidth={5} />
    <rect x={104} y={460} width={252} height={430} fill="none" stroke="#6a401f" strokeWidth={8} />
    <rect x={104} y={1090} width={252} height={350} fill="none" stroke="#6a401f" strokeWidth={8} />
    <rect x={HANDLE[0] - 16} y={HANDLE[1] - 56} width={32} height={120} rx={6} fill="#d0a848" stroke={INK} strokeWidth={5} />
    {/* window, right */}
    <rect x={800} y={420} width={250} height={420} fill="#e9dfcc" stroke={INK} strokeWidth={6} />
    <rect x={822} y={442} width={206} height={376} fill={lit ? '#5a5f9a' : '#1c2a5e'} stroke={INK} strokeWidth={4} />
    <line x1={925} y1={442} x2={925} y2={818} stroke="#e9dfcc" strokeWidth={14} /><circle cx={980} cy={520} r={22} fill="#eef2ff" />
    {/* ceiling lamp */}
    <line x1={620} y1={0} x2={620} y2={170} stroke={INK} strokeWidth={6} />
    <path d="M 560 170 h 120 l 30 70 h -180 Z" fill="#3a2a22" stroke={INK} strokeWidth={6} strokeLinejoin="round" />
    <ellipse cx={620} cy={246} rx={44} ry={18} fill={lit ? '#fff3c4' : '#5a5a62'} stroke={INK} strokeWidth={5} />
    {lit && <><Glow x={620} y={260} r={620} o={0.7} /><Glow x={620} y={250} r={110} /></>}
  </g>
);

// 1 · the door will not open
export const K1: React.FC = () => {
  const g = { x: 690, y: 1560, s: 1.55, flip: true };
  const h = loc(g, HANDLE[0] + 26, HANDLE[1]);
  return (
    <Shot bg="#8d5f3c">
      <Room lit />
      <ellipse cx={690} cy={1568} rx={210} ry={26} fill="#000" opacity={0.3} filter="url(#k-blur)" />
      <path d={`M ${HANDLE[0]} ${HANDLE[1]} h 60`} stroke={INK} strokeWidth={22} strokeLinecap="round" /><path d={`M ${HANDLE[0]} ${HANDLE[1]} h 60`} stroke="#e2bc5a" strokeWidth={12} strokeLinecap="round" />
      <Guy {...g} {...STU} lean={-16} tilt={4} expr="strain" look={[0.7, 0.3]} hands={[[h[0] + 4, h[1] + 16], [h[0], h[1] - 8]]} feet={[[40, 0], [-110, 0]]} elbow={[1, 1]} />
      {/* effort marks */}
      <g stroke={INK} strokeWidth={7} strokeLinecap="round">{[[250, 900, 210, 870], [240, 960, 190, 960], [250, 1110, 205, 1140]].map(([a, b, c, d], i) => <line key={i} x1={a} y1={b} x2={c} y2={d} />)}</g>
      <g fill="#bfe3ff" stroke={INK} strokeWidth={4}>{[[790, 600], [820, 660]].map(([x, y], i) => <path key={i} d={`M ${x} ${y} q 14 20 0 30 q -14 -10 0 -30 Z`} />)}</g>
    </Shot>
  );
};
// 2 · the power cuts
export const K2: React.FC = () => {
  const g = { x: 640, y: 1560, s: 1.55, flip: true };
  const h = loc(g, HANDLE[0] + 26, HANDLE[1]);
  return (
    <Shot bg="#10173a">
      <Room lit={false} />
      <path d={`M ${HANDLE[0]} ${HANDLE[1]} h 60`} stroke={INK} strokeWidth={22} strokeLinecap="round" /><path d={`M ${HANDLE[0]} ${HANDLE[1]} h 60`} stroke="#e2bc5a" strokeWidth={12} strokeLinecap="round" />
      <Guy {...g} {...STU} lean={-4} tilt={-14} expr="shock" look={[-0.3, -0.9]} hands={[[h[0], h[1]], [-70, -250]]} elbow={[1, -1]} />
      <Night o={0.72} />
      <polygon points="822,442 1028,442 760,1920 200,1920" fill="#8fa6ff" opacity={0.13} style={{ mixBlendMode: 'screen' }} />
      <circle cx={980} cy={520} r={150} fill="url(#k-moon)" style={{ mixBlendMode: 'screen' }} />
      {/* the lamp just died */}
      <g stroke="#cfd8ff" strokeWidth={6} strokeLinecap="round" opacity={0.8}>{[[540, 300, 500, 340], [620, 320, 620, 372], [700, 300, 740, 340]].map(([a, b, c, d], i) => <line key={i} x1={a} y1={b} x2={c} y2={d} />)}</g>
    </Shot>
  );
};
const Facade: React.FC<{ win: [number, number, number, number]; inside: React.ReactNode; warm?: boolean }> = ({ win: [x, y, w, h], inside, warm }) => (
  <g>
    <rect width={W} height={H} fill="url(#k-night)" />
    <rect x={x} y={y} width={w} height={h} fill={warm ? '#3a3040' : '#0c1228'} />
    <clipPath id="k-win"><rect x={x} y={y - 400} width={w + 600} height={h + 400} /></clipPath>
    {inside}
    <path d={`M -10 140 H ${W + 10} V 1500 H -10 Z M ${x} ${y} V ${y + h} H ${x + w} V ${y} Z`} fill="url(#k-wall)" fillRule="evenodd" stroke={INK} strokeWidth={6} />
    {Array.from({ length: 22 }, (_, i) => <line key={i} x1={0} y1={200 + i * 60} x2={W} y2={200 + i * 60} stroke="#2c3759" strokeWidth={3} opacity={0.5} />)}
    <rect x={x} y={y} width={w} height={h} fill="none" stroke="#e9dfcc" strokeWidth={22} /><rect x={x - 11} y={y - 11} width={w + 22} height={h + 22} fill="none" stroke={INK} strokeWidth={5} />
    <rect x={x - 30} y={y + h + 6} width={w + 60} height={28} fill="#cfc5b2" stroke={INK} strokeWidth={5} />
    <rect y={1500} width={W} height={420} fill="url(#k-pave)" /><rect y={1500} width={W} height={20} fill="#56617f" />
    {[0, 1, 2, 3, 4, 5].map((i) => <line key={i} x1={i * 230 - 40} y1={1520} x2={i * 300 - 240} y2={1920} stroke="#283050" strokeWidth={4} />)}
    <circle cx={930} cy={110} r={34} fill="#eef2ff" /><circle cx={930} cy={110} r={150} fill="url(#k-moon)" />
  </g>
);
// 3 · he shouts from the window
export const K3: React.FC = () => {
  const win: [number, number, number, number] = [250, 420, 520, 620];
  const g = { x: 520, y: 1330, s: 1.5 };
  return (
    <Shot bg="#0a1030">
      <Facade win={win} inside={null} />
      <rect x={win[0]} y={win[1]} width={win[2]} height={win[3]} fill="#0c1228" />
      <g clipPath="url(#k-win)"><Guy {...g} {...STU} lean={16} tilt={-6} expr="shout" look={[0.8, 0.5]} hands={[[150, -400], [185, -300]]} elbow={[-1, -1]} /></g>
      <rect x={win[0] - 30} y={win[1] + win[2] + 106} width={win[2] + 60} height={28} fill="#cfc5b2" stroke={INK} strokeWidth={5} />
      <path d={`M -10 ${win[1] + win[3] + 34} H ${W + 10} V 1500 H -10 Z`} fill="url(#k-wall)" />
      {/* shout lines */}
      <g stroke="#fff" strokeWidth={10} strokeLinecap="round" fill="none">{[0, 1, 2].map((i) => <path key={i} d={`M ${830 + i * 50} ${760 - i * 26} q ${30 + i * 8} ${50 + i * 14} 0 ${100 + i * 28}`} />)}</g>
      {/* the friend, far below, walking away */}
      <Guy x={760} y={1800} s={0.62} {...FRD} expr="calm" hands={[[60, -250], [-50, -240]]} feet={[[-70, 0], [70, 0]]} />
      <Night o={0.35} />
    </Shot>
  );
};
// 4 · the friend has his earbuds in
export const K4: React.FC = () => (
  <Shot bg="#0a1030">
    <Facade win={[90, 300, 260, 330]} inside={null} />
    <g transform="translate(0 0)"><Guy x={200} y={760} s={0.5} {...STU} expr="shout" lean={10} hands={[[120, -470], [150, -430]]} elbow={[-1, -1]} /></g>
    <rect x={60} y={636} width={320} height={28} fill="#cfc5b2" stroke={INK} strokeWidth={5} /><rect x={-10} y={664} width={500} height={130} fill="#34426a" />
    <ellipse cx={600} cy={1790} rx={230} ry={28} fill="#000" opacity={0.4} filter="url(#k-blur)" />
    <Guy x={590} y={1780} s={1.7} {...FRD} expr="calm" lean={4} tilt={-6} hands={[[90, -250], [-70, -240]]} feet={[[-80, 0], [84, 0]]} elbow={[-1, 1]} />
    {/* music notes */}
    <g fill="#fff" stroke={INK} strokeWidth={4}>{[[330, 1010, 1], [250, 900, 0.8], [900, 960, 0.9]].map(([x, y, k], i) => <g key={i} transform={`translate(${x} ${y}) scale(${k}) rotate(${i * 14 - 10})`}><ellipse cx={0} cy={40} rx={22} ry={16} /><rect x={14} y={-50} width={10} height={92} /><path d="M 14 -50 q 40 4 46 40 q -20 -20 -46 -14 Z" /></g>)}</g>
    <Night o={0.3} />
  </Shot>
);
const Desk: React.FC<{ y: number }> = ({ y }) => (<g><rect y={y} width={W} height={H - y} fill="#5a3820" /><rect y={y} width={W} height={36} fill="#8a5a36" stroke={INK} strokeWidth={6} /></g>);
const Bulb: React.FC<{ lit?: boolean; dead?: boolean }> = ({ lit, dead }) => (
  <g>
    <rect x={-20} y={-6} width={40} height={42} rx={6} fill="#b9bcc2" stroke={INK} strokeWidth={5} />
    <path d="M -22 -6 C -62 -30 -58 -118 0 -120 C 58 -118 62 -30 22 -6 Z" fill={lit ? '#fff3b0' : dead ? '#8b8a86' : '#e8eef6'} stroke={INK} strokeWidth={6} strokeLinejoin="round" />
    <path d={dead ? 'M -12 -20 l 6 -30 M 12 -20 l -4 -22' : 'M -12 -20 l 6 -40 l 6 14 l 6 -14 l 6 40'} fill="none" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
  </g>
);
// 5 · six volts into a three-volt bulb
export const K5: React.FC = () => {
  const g = { x: 560, y: 1700, s: 1.75 };
  const bulb: Pt = [700, 1010];
  return (
    <Shot bg="#141b3a">
      <rect width={W} height={H} fill="#1a2348" />
      <rect x={120} y={240} width={520} height={330} fill="#22332e" stroke="#6a4a30" strokeWidth={18} />
      <Guy {...g} {...STU} lean={-10} tilt={-8} expr="shock" look={[0.5, 0.6]} hands={[loc(g, bulb[0] + 150, bulb[1] + 150), loc(g, 330, 1200)]} elbow={[-1, 1]} />
      <Desk y={1240} />
      {/* 6 V pack, wire, bulb on its stand */}
      <g transform="translate(150 1120)"><rect width={300} height={130} rx={16} fill="#22232a" stroke={INK} strokeWidth={6} />{[0, 1, 2, 3].map((i) => <rect key={i} x={18 + i * 68} y={16} width={56} height={98} rx={10} fill={i % 2 ? '#d2a23a' : '#2f5fa6'} stroke={INK} strokeWidth={4} />)}</g>
      <rect x={220} y={1010} width={160} height={84} rx={14} fill="#fff" stroke={INK} strokeWidth={6} /><text x={300} y={1072} textAnchor="middle" style={{ font: '900 62px Inter, sans-serif' }} fill={INK}>6 V</text>
      <path d={`M 450 1180 C 560 1100 600 1260 ${bulb[0] - 14} ${bulb[1] + 150}`} fill="none" stroke={INK} strokeWidth={16} strokeLinecap="round" /><path d={`M 450 1180 C 560 1100 600 1260 ${bulb[0] - 14} ${bulb[1] + 150}`} fill="none" stroke="#d2382e" strokeWidth={8} strokeLinecap="round" />
      <rect x={bulb[0] - 60} y={bulb[1] + 150} width={120} height={90} rx={8} fill="#8a5a36" stroke={INK} strokeWidth={6} />
      <g transform={`translate(${bulb[0]} ${bulb[1] + 116}) scale(1.5)`}><Bulb lit /></g>
      <rect x={bulb[0] + 110} y={bulb[1] - 150} width={160} height={84} rx={14} fill="#fff" stroke={INK} strokeWidth={6} /><text x={bulb[0] + 190} y={bulb[1] - 88} textAnchor="middle" style={{ font: '900 62px Inter, sans-serif' }} fill={INK}>3 V</text>
      <Night o={0.5} />
      {/* the flash */}
      <Glow x={bulb[0]} y={bulb[1] + 30} r={620} /><Glow x={bulb[0]} y={bulb[1] + 30} r={220} />
      <g stroke="#fff6c8" strokeWidth={14} strokeLinecap="round">{Array.from({ length: 10 }, (_, i) => { const a = (i * 36 - 90) * Math.PI / 180; return <line key={i} x1={bulb[0] + Math.cos(a) * 170} y1={bulb[1] + 30 + Math.sin(a) * 170} x2={bulb[0] + Math.cos(a) * 250} y2={bulb[1] + 30 + Math.sin(a) * 250} />; })}</g>
    </Shot>
  );
};
const Torch: React.FC = () => (
  <g>
    <path d="M 20 -70 C -40 -60 -70 -24 -70 0 C -70 24 -40 60 20 70 Z" fill="#d9d2c4" stroke={INK} strokeWidth={6} strokeLinejoin="round" />
    <path d="M 20 -64 C -30 -52 -54 -22 -54 0 C -54 22 -30 52 20 64" fill="#cfd6e2" stroke="#7d8798" strokeWidth={4} />
    <ellipse cx={20} cy={0} rx={12} ry={66} fill="#fff3b0" stroke={INK} strokeWidth={5} />
  </g>
);
// 6 · foil + bowl = a beam
export const K6: React.FC = () => {
  const g = { x: 330, y: 1700, s: 1.75 };
  const t: Pt = [660, 1080];
  return (
    <Shot bg="#141b3a">
      <rect width={W} height={H} fill="#1a2348" />
      <rect x={90} y={200} width={560} height={350} fill="#22332e" stroke="#6a4a30" strokeWidth={18} />
      <g stroke="#e8ebe2" strokeWidth={7} fill="none" strokeLinecap="round"><path d="M 250 260 C 200 320 200 430 250 490" />{[300, 350, 400, 450].map((y) => <path key={y} d={`M 290 375 L 232 ${y} H 560 m -24 -14 l 24 14 l -24 14`} />)}</g>
      <Guy {...g} {...STU} lean={4} tilt={-4} expr="idea" look={[0.8, 0.2]} hands={[loc(g, t[0] - 70, t[1] + 60), loc(g, t[0] - 60, t[1] + 10)]} elbow={[1, 1]} />
      <Desk y={1300} />
      <g transform={`translate(${t[0]} ${t[1]}) scale(1.5)`}><Torch /></g>
      <Night o={0.5} />
      <polygon points={`${t[0] + 30},${t[1] - 96} ${t[0] + 30},${t[1] + 96} 1080,1210 1080,780`} fill="url(#k-beam)" style={{ mixBlendMode: 'screen' }} />
      <Glow x={t[0] + 30} y={t[1]} r={260} /><Glow x={1060} y={1000} r={300} o={0.8} />
      {/* idea sparks */}
      <g stroke="#ffe27a" strokeWidth={10} strokeLinecap="round">{[[250, 700, 200, 640], [330, 660, 320, 590], [420, 690, 450, 630]].map(([a, b, c, d], i) => <line key={i} x1={a} y1={b} x2={c} y2={d} />)}</g>
    </Shot>
  );
};
// 7 · two flashes: he looks up
export const K7: React.FC = () => {
  const win: [number, number, number, number] = [80, 330, 330, 400];
  const torch: Pt = [400, 590], spot: Pt = [560, 1700];
  const g = { x: 190, y: 900, s: 0.62 };
  return (
    <Shot bg="#0a1030">
      <Facade win={win} inside={null} warm />
      <rect x={win[0]} y={win[1]} width={win[2]} height={win[3]} fill="#2c2636" />
      <Guy {...g} {...STU} lean={12} expr="smug" look={[0.7, 0.7]} hands={[loc(g, torch[0] - 40, torch[1] + 26), loc(g, torch[0] - 30, torch[1] - 6)]} elbow={[-1, -1]} />
      <rect x={win[0] - 30} y={win[1] + win[3] + 6} width={win[2] + 60} height={28} fill="#cfc5b2" stroke={INK} strokeWidth={5} />
      <path d={`M -10 ${win[1] + win[3] + 34} H 470 V 1000 H -10 Z`} fill="#34426a" />
      <g transform={`translate(${torch[0]} ${torch[1]}) rotate(62) scale(0.62)`}><Torch /></g>
      <ellipse cx={850} cy={1790} rx={200} ry={26} fill="#000" opacity={0.4} filter="url(#k-blur)" />
      <Guy x={850} y={1780} s={1.5} flip {...FRD} expr="shock" lean={-6} tilt={-22} look={[0.5, -0.9]} hands={[[80, -260], [-60, -250]]} feet={[[-50, 0], [60, 0]]} elbow={[-1, 1]} />
      <Night o={0.4} />
      <polygon points={`${torch[0] - 10},${torch[1] + 30} ${torch[0] + 34},${torch[1] + 6} ${spot[0] + 230},${spot[1]} ${spot[0] - 230},${spot[1]}`} fill="url(#k-beam)" opacity={0.75} style={{ mixBlendMode: 'screen' }} />
      <ellipse cx={spot[0]} cy={spot[1]} rx={250} ry={62} fill="url(#k-glow)" style={{ mixBlendMode: 'screen' }} />
      <Glow x={torch[0] + 10} y={torch[1] + 14} r={150} />
      <g stroke="#fff" strokeWidth={9} strokeLinecap="round">{[[690, 1040, 650, 990], [760, 1000, 750, 940], [840, 1010, 870, 950]].map(([a, b, c, d], i) => <line key={i} x1={a} y1={b} x2={c} y2={d} />)}</g>
    </Shot>
  );
};
// 8 · style test: full figure wiring the bulb, detailed room (bricks, wood grain, window light)
const rnd = (i: number) => { const x = Math.sin(i * 127.1) * 43758.5453; return x - Math.floor(x); };
export const K8: React.FC = () => {
  const g = { x: 250, y: 1530, s: 1.75 };
  const BR = ['#a5533a', '#b25c40', '#9a4a34', '#b8674a', '#a8563c'];
  return (
    <Shot bg="#a5533a">
      <defs>
        <linearGradient id="k8-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#8fc0ea" /><stop offset="1" stopColor="#dcecf8" /></linearGradient>
        <linearGradient id="k8-floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#9a6a42" /><stop offset="1" stopColor="#6a4226" /></linearGradient>
        <linearGradient id="k8-bench" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#8a5a34" /><stop offset="1" stopColor="#5e3a20" /></linearGradient>
        <linearGradient id="k8-light" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff" stopOpacity={0.28} /><stop offset="0.6" stopColor="#fff" stopOpacity={0} /></linearGradient>
        <radialGradient id="k8-vig" cx="0.45" cy="0.45" r="0.8"><stop offset="0.6" stopColor="#000" stopOpacity={0} /><stop offset="1" stopColor="#000" stopOpacity={0.4} /></radialGradient>
        <filter id="k8-far"><feGaussianBlur stdDeviation="5" /></filter>
      </defs>
      {/* brick wall */}
      <rect width={W} height={1500} fill="#d9cdbd" />
      {Array.from({ length: 26 }, (_, r) => Array.from({ length: 9 }, (_, c) => {
        const x = c * 150 - (r % 2 ? 75 : 0) - 20, y = r * 58, k = rnd(r * 13 + c);
        return <g key={`${r}-${c}`}><rect x={x} y={y} width={142} height={50} rx={5} fill={BR[Math.floor(k * 5)]} /><rect x={x} y={y} width={142} height={10} rx={5} fill="#fff" opacity={0.1} /><rect x={x} y={y + 40} width={142} height={10} rx={5} fill="#000" opacity={0.14} /></g>;
      }))}
      {/* window with daylight */}
      <g>
        <rect x={40} y={170} width={400} height={560} fill="#f1ebe0" stroke={INK} strokeWidth={6} />
        <rect x={68} y={198} width={344} height={504} fill="url(#k8-sky)" stroke={INK} strokeWidth={4} />
        <g filter="url(#k8-far)"><ellipse cx={130} cy={640} rx={120} ry={90} fill="#5f9a54" /><ellipse cx={330} cy={660} rx={130} ry={80} fill="#4c8546" /><rect x={230} y={520} width={120} height={180} fill="#b98a6a" /><polygon points="210,520 290,450 370,520" fill="#a8523a" /><ellipse cx={300} cy={290} rx={90} ry={26} fill="#fff" opacity={0.9} /></g>
        <rect x={228} y={198} width={24} height={504} fill="#f1ebe0" stroke={INK} strokeWidth={4} /><rect x={68} y={430} width={344} height={22} fill="#f1ebe0" stroke={INK} strokeWidth={4} />
        <rect x={16} y={726} width={448} height={34} fill="#e2d9c8" stroke={INK} strokeWidth={6} />
      </g>
      {/* shelf with jars */}
      <rect x={620} y={420} width={420} height={26} fill="#7a4c2a" stroke={INK} strokeWidth={5} />
      {[[660, '#7fb0c9'], [760, '#d8b25a'], [860, '#9cc48a'], [950, '#c97f7f']].map(([x, c], i) => <g key={i}><rect x={x as number} y={330 + (i % 2) * 14} width={64} height={90 - (i % 2) * 14} rx={10} fill={c as string} stroke={INK} strokeWidth={5} /><rect x={(x as number) + 8} y={318 + (i % 2) * 14} width={48} height={16} rx={4} fill="#d9d2c4" stroke={INK} strokeWidth={4} /></g>)}
      {/* floor planks in perspective */}
      <rect y={1500} width={W} height={420} fill="url(#k8-floor)" /><rect y={1486} width={W} height={26} fill="#5a361e" stroke={INK} strokeWidth={4} />
      {Array.from({ length: 9 }, (_, i) => <line key={i} x1={i * 150 - 60} y1={1512} x2={i * 250 - 480} y2={1920} stroke="#4e2e18" strokeWidth={5} />)}
      {Array.from({ length: 14 }, (_, i) => <path key={i} d={`M ${rnd(i) * 1000} ${1560 + rnd(i + 9) * 330} q 60 -8 130 0`} stroke="#5a381f" strokeWidth={3} fill="none" opacity={0.6} />)}
      {/* workbench */}
      <g>
        <ellipse cx={840} cy={1530} rx={300} ry={30} fill="#000" opacity={0.3} filter="url(#k-blur)" />
        <rect x={640} y={1120} width={460} height={400} fill="url(#k8-bench)" stroke={INK} strokeWidth={6} />
        {[1200, 1290, 1380, 1460].map((y) => <path key={y} d={`M 650 ${y} q 200 -12 440 0`} stroke="#4a2c16" strokeWidth={3} fill="none" opacity={0.7} />)}
        <rect x={610} y={1070} width={500} height={56} rx={6} fill="#a87444" stroke={INK} strokeWidth={6} />
        <path d="M 620 1084 q 240 -10 480 0" stroke="#c99560" strokeWidth={5} fill="none" />
        <rect x={700} y={1230} width={300} height={130} rx={8} fill="#6e4426" stroke={INK} strokeWidth={5} /><circle cx={850} cy={1295} r={14} fill="#d0a848" stroke={INK} strokeWidth={4} />
      </g>
      {/* battery pack and the bulb in its holder */}
      <g transform="translate(800 962)"><rect width={250} height={110} rx={14} fill="#26272e" stroke={INK} strokeWidth={6} />{[0, 1].map((i) => <g key={i}><rect x={16 + i * 114} y={14} width={104} height={82} rx={12} fill={i ? '#d2a23a' : '#2f6db3'} stroke={INK} strokeWidth={5} /><rect x={16 + i * 114} y={14} width={104} height={18} rx={9} fill="#fff" opacity={0.25} /></g>)}<path d="M 110 30 l -16 26 h 16 l -10 26 l 30 -34 h -16 l 12 -18 Z" fill="#ffd84a" stroke={INK} strokeWidth={4} strokeLinejoin="round" /></g>
      <g transform="translate(730 1066)"><rect x={-46} y={-40} width={92} height={40} rx={6} fill="#8a5a36" stroke={INK} strokeWidth={5} /><g transform="translate(0 -74) scale(1.1)"><Bulb /></g></g>
      {/* wires */}
      {[['#d2382e', 'M 600 930 C 680 870 770 920 812 990'], ['#22232a', 'M 548 1066 C 590 1150 680 1090 700 1046']].map(([c, d], i) => <g key={i} fill="none" strokeLinecap="round"><path d={d} stroke={INK} strokeWidth={18} /><path d={d} stroke={c} strokeWidth={10} /></g>)}
      <ellipse cx={330} cy={1540} rx={230} ry={30} fill="#000" opacity={0.35} filter="url(#k-blur)" />
      <Guy {...g} {...STU2} lean={34} tilt={2} expr="angry" look={[0.6, 0.8]} grip hands={[loc(g, 622, 948), loc(g, 570, 1050)]} feet={[[-70, 0], [50, 0]]} elbow={[1, 1]} />
      <rect width={W} height={H} fill="url(#k8-light)" style={{ mixBlendMode: 'screen' }} /><rect width={W} height={H} fill="url(#k8-vig)" />
    </Shot>
  );
};
export const STICK: [string, React.FC][] = [['08-style-test', K8], ['01-door-stuck', K1], ['02-power-cut', K2], ['03-shout', K3], ['04-earbuds', K4], ['05-bulb-burns', K5], ['06-foil-beam', K6], ['07-he-looks-up', K7]];
