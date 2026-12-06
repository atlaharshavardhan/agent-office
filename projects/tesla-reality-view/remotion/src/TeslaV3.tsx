import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig, interpolate, delayRender, continueRender } from "remotion";
import tracksV2 from "./tracks_v2.json";
import feedsJson from "./feeds.json";
import nnJson from "./nn.json";
import dotsJson from "./nn_dots.json";
import orgJson from "./nn_org.json";
import recogJson from "./nn_recog.json";
import feedDotsJson from "./nn_feeddots.json";

const W = 1080, H = 1920;
const CY = "#50dcff", GREY = "rgba(150,158,170,0.9)";
// scene starts in base.mp4 (seconds)
// 42s cut: hook, rise, cameras, detection, neural-net explainer, car screen, turn, AI view
const NN_D = 74 / 30; // network section shortened by 74 frames
const S = { s1: 0, s2: 4.0, s3a: 10.4, s4: 13.4, s3b: 17.6, car: 28.4 - NN_D, s5: 32.2 - NN_D + 1.5, s6: 35.8 - NN_D + 1.5, end: 36.9, out: 40 };
// network timeline was authored on the long cut: map real time -> authored time (dots + network play faster)
const NN_A = 7.46, nnWarp = (u: number) => (u < 1 ? u : u < NN_A - NN_D ? 1 + (u - 1) * (NN_A - 1) / (NN_A - NN_D - 1) : u + NN_D);
const CAR_F0 = 9;
const CAR_K = 159 / 114; // in-car clip stretched to hold the screen longer // first frame of the in-car clip used
const TURN_K = 5.0 / 3.6; // turn shot sped up to fit
const ease = (t: number) => { const x = Math.max(0, Math.min(1, t)); return x * x * (3 - 2 * x); };
const ramp = (t: number, a: number, d: number) => ease((t - a) / d);

// ---------- fonts
const fontHandle = typeof window !== "undefined" ? delayRender("fonts") : 0;
if (typeof window !== "undefined") {
  const fs = [["Inter", "Inter-Bold.otf", "700"], ["Inter", "Inter-SemiBold.otf", "600"], ["Inter", "Inter-Medium.otf", "500"], ["Poppins", "Poppins-Bold.ttf", "700"], ["Poppins", "Poppins-SemiBold.ttf", "600"]];
  Promise.all(fs.map(([f, file, w]) => new FontFace(f, `url(${staticFile("fonts/" + file)})`, { weight: w }).load().then((ff) => (document as any).fonts.add(ff))))
    .then(() => continueRender(fontHandle)).catch(() => continueRender(fontHandle));
}

// ---------- captions: chunks per voice line, [keyword] in brackets
const LINES: [number, number, string[]][] = [
  [0.2, 4.93, ["What if your Tesla could see everything around it...", "from a camera that doesn't even exist?"]],
  [5.3, 10.02, ["There's no drone up here.", "This view is built by [AI,]", "from [eight] [cameras] on the car."]],
  [10.5, 12.8, ["Front, sides and rear,", "all filming at once."]],
  [13.5, 17.46, ["Every frame, it spots [cars,] [people] and [lights,]", "and [tracks] each one."]],
  [17.7, 19.72, ["Each frame breaks", "into tiny [dots.]"]],
  [20.05, 21.78, ["They flash through its", "[neural] [network,]"]],
  [22.59, 25.64, ["and out come the answers:", "[car,] [person,] [traffic] [light.]"]],
  [26.53, 28.84, ["All eight views become", "one live [3D] [map.]"]],
  [29.4, 33.69, ["So it [plans] the [path:]", "[slow] [down,] wait for", "the pedestrian, then turn."]],
  [35.45, 36.72, ["It's not a [camera] [feed."]],
];
type Word = { w: string; key: boolean; t0: number; t1: number };
type Chunk = { t0: number; t1: number; words: Word[] };
const CHUNKS: Chunk[] = [];
for (const [a, b, chunks] of LINES) {
  const total = chunks.reduce((s, c) => s + c.replace(/[\[\]]/g, "").length, 0);
  let t = a;
  for (const c of chunks) {
    const clean = c.replace(/[\[\]]/g, "");
    const dur = ((b - a) * clean.length) / total;
    const toks = c.split(" ");
    const tl = toks.reduce((s, x) => s + x.replace(/[\[\]]/g, "").length + 1, 0);
    let tw = t; const words: Word[] = [];
    for (const tok of toks) {
      const key = tok.startsWith("[");
      const w = tok.replace(/[\[\]]/g, "");
      const d = (dur * (w.length + 1)) / tl;
      words.push({ w, key, t0: tw, t1: tw + d }); tw += d;
    }
    CHUNKS.push({ t0: t, t1: t + dur, words }); t += dur;
  }
}
const TITLE_END = 2.9;
const CAP_Y = 1290; // lower third, inside the Shorts / Reels safe area
const Captions: React.FC<{ t: number }> = ({ t }) => {
  if (t < TITLE_END || t >= S.end) return null; // hook title owns the start, end card owns the finish
  let i = -1; for (let k = 0; k < CHUNKS.length; k++) if (t >= CHUNKS[k].t0 - 0.12) i = k;
  if (i < 0) return null;
  const c = CHUNKS[i]; const next = CHUNKS[i + 1];
  const tEnd = next && next.t0 - c.t1 < 0.6 ? next.t0 - 0.12 : c.t1 + 0.35;
  if (t >= tEnd) return null;
  const op = Math.min(ramp(t, c.t0 - 0.12, 0.12), 1 - ramp(t, tEnd - 0.1, 0.1));
  const y = CAP_Y + 12 * (1 - ramp(t, c.t0 - 0.12, 0.2));
  let act = -1; c.words.forEach((w, k) => { if (t >= w.t0) act = k; });
  return (
    <div style={{ position: "absolute", top: y, left: 70, width: 940, textAlign: "center", opacity: op }}>
      <div style={{ display: "inline-block", padding: "16px 30px 20px", borderRadius: 22, background: "rgba(5,8,13,0.72)", backdropFilter: "blur(8px)", boxShadow: "0 8px 30px rgba(0,0,0,0.45)", fontFamily: "Poppins", fontWeight: 600, fontSize: 64, lineHeight: 1.22, letterSpacing: -0.5, textShadow: "0 2px 10px rgba(0,0,0,0.8)" }}>
        {c.words.map((w, k) => {
          const on = k === act;
          const said = k <= act;
          const col = w.key ? (said ? CY : "rgba(150,230,255,0.75)") : said ? "#ffffff" : "rgba(222,227,234,0.78)";
          const sp = k < c.words.length - 1 ? " " : "";
          if (on) return <React.Fragment key={k}><span style={{ display: "inline-block", color: "#ffffff", fontWeight: 700, padding: "0 14px", margin: "0 -4px", borderRadius: 14,
            background: "linear-gradient(180deg, #3d86ff, #2a63e0)", boxShadow: "0 4px 16px rgba(40,100,255,0.45)", lineHeight: 1.12 }}>{w.w}</span>{sp}</React.Fragment>;
          return <span key={k} style={{ color: col, fontWeight: w.key ? 700 : 600 }}>{w.w + sp}</span>;
        })}
      </div>
    </div>
  );
};

// ---------- hook title, on screen from frame 1
const HookTitle: React.FC<{ t: number }> = ({ t }) => {
  const op = 1 - ramp(t, TITLE_END - 0.35, 0.3);
  if (op <= 0) return null;
  const s = 1.06 - 0.06 * ease(t / 0.35);
  return (
    <div style={{ position: "absolute", top: 230, width: W, textAlign: "center", opacity: op, transform: `scale(${s})`, transformOrigin: "540px 120px",
      fontFamily: "Inter", fontWeight: 700, fontSize: 92, lineHeight: 1.08, letterSpacing: -1, textShadow: "0 4px 30px rgba(0,0,0,0.7)" }}>
      <div style={{ color: "white" }}>A CAMERA THAT</div>
      <div style={{ color: CY }}>DOESN'T EXIST?</div>
    </div>
  );
};

// ---------- mapping of base-plate points through each scene's own zoom
const mapZoom = (px: number, py: number, z: number, cx: number, cy: number) => {
  const w = W / z, h = H / z;
  const x0 = Math.min(Math.max(cx - w / 2, 0), W - w), y0 = Math.min(Math.max(cy - h / 2, 0), H - h);
  return [(px - x0) * z, (py - y0) * z];
};
const Callout: React.FC<{ p: number[]; dx: number; dy: number; label: string; op: number; dot?: boolean }> = ({ p, dx, dy, label, op, dot = true }) => {
  if (op <= 0.001) return null;
  const q = [p[0] + dx, p[1] + dy]; const right = dx >= 0; const L = 110 * op;
  const e = [q[0] + (right ? L : -L), q[1]];
  return (
    <div style={{ position: "absolute", inset: 0, opacity: Math.min(1, op * 1.4) }}>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {dot && <circle cx={p[0]} cy={p[1]} r={15} fill="none" stroke={CY} strokeOpacity={0.5} strokeWidth={2} />}
        {dot && <circle cx={p[0]} cy={p[1]} r={6} fill={CY} />}
        <polyline points={`${p[0]},${p[1]} ${p[0] + dx * op},${p[1] + dy * op} ${op > 0.99 ? `${e[0]},${e[1]}` : ""}`} fill="none" stroke="white" strokeOpacity={0.75} strokeWidth={2} />
      </svg>
      <div style={{ position: "absolute", top: q[1] - 54, left: right ? q[0] + 4 : undefined, right: right ? undefined : W - q[0] - 4,
        fontFamily: "Inter", fontWeight: 700, fontSize: 31, letterSpacing: 1.5, color: "#eef3f8", padding: "7px 15px",
        background: "rgba(8,12,18,0.72)", border: "1px solid rgba(255,255,255,0.22)", borderRadius: 8, opacity: ramp(op, 0.6, 0.4), whiteSpace: "nowrap" }}>{label}</div>
    </div>
  );
};
const HOOK_K: [number, number[]][] = [[15, [243, 665, 1005, 1264]], [30, [260, 713, 929, 1210]], [60, [313, 778, 767, 1156]], [90, [346, 810, 691, 1134]], [115, [362, 830, 668, 1118]]];
const HookLock: React.FC<{ t: number }> = ({ t }) => {
  const f = t * 30; if (f < 14 || f > 118) return null;
  let i = 0; while (i < HOOK_K.length - 2 && f > HOOK_K[i + 1][0]) i++;
  const [fa, A] = HOOK_K[i], [fb, B] = HOOK_K[i + 1], k = Math.max(0, Math.min(1, (f - fa) / (fb - fa)));
  const [x0, y0, x1, y1] = A.map((v, j) => v + (B[j] - v) * k);
  const lk = ease((t - 0.55) / 0.35), op = ramp(t, 0.5, 0.2) * (1 - ramp(t, 3.55, 0.35)), snap = 1 + 0.18 * (1 - lk);
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, hw = ((x1 - x0) / 2) * snap, hh = ((y1 - y0) / 2) * snap, L = Math.min(60, hw * 0.35);
  const X0 = cx - hw, X1 = cx + hw, Y0 = cy - hh, Y1 = cy + hh, sc = (t - 0.6) / 0.6;
  return (
    <div style={{ position: "absolute", inset: 0, opacity: op }}>
      <svg width={W} height={H} style={{ position: "absolute", filter: "drop-shadow(0 0 6px rgba(80,220,255,0.5))" }}>
        {[[X0, Y0, 1, 1], [X1, Y0, -1, 1], [X0, Y1, 1, -1], [X1, Y1, -1, -1]].map(([px, py, dx, dy], j) => <polyline key={j} points={`${px},${py + dy * L} ${px},${py} ${px + dx * L},${py}`} fill="none" stroke={CY} strokeWidth={3.5} strokeLinecap="round" />)}
        {sc > 0 && sc < 1 && <rect x={X0} y={Y0 + (Y1 - Y0) * sc - 2} width={X1 - X0} height={3} fill={CY} opacity={0.55 * (1 - sc)} />}
      </svg>
      <div style={{ position: "absolute", left: X0, top: Y0 - 46, fontFamily: "Inter", fontWeight: 700, fontSize: 24, letterSpacing: 2, color: CY, padding: "4px 10px", background: "rgba(5,12,20,0.7)", border: "1px solid rgba(80,220,255,0.5)", borderRadius: 6, opacity: ramp(t, 0.85, 0.25) }}>TESLA · TRACKING</div>
    </div>
  );
};
const Callouts: React.FC<{ t: number }> = ({ t }) => {
  const out: React.ReactNode[] = [];
  if (t < 4.1) out.push(<HookLock key="hl" t={t} />);
  // S4: tracked boxes on the real cars and people in the shot
  if (t >= S.s4 && t < S.s3b) {
    const v = t - S.s4, u = v + 1.8, hide = 1 - ramp(v, 4.12, 0.08); // shot starts 1.8s in
    const tb = TR.B;
    const focus = 1 - 0.55 * ramp(u, 4.0, 0.4); // others dim once the crossing person is locked
    out.push(<TrackBox key="b1" tr={tb.carR} u={u} label="CAR" op={ramp(v, 0.15, 0.3) * hide * focus} />);
    out.push(<TrackBox key="b2" tr={tb.carL} u={u} label="CAR" op={ramp(v, 0.4, 0.3) * (1 - ramp(u, 3.6, 0.3)) * hide} />);
    out.push(<TrackBox key="b3" tr={tb.pW} u={u} label="PERSON" small op={ramp(v, 0.7, 0.3) * hide * focus} />);
    out.push(<TrackBox key="b4" tr={tb.pX} u={u} label="PERSON · CROSSING" hero op={ramp(u, 4.0, 0.35) * hide} />);
  }
  // S5: planned route from the real car's position into the right turn
  if (t >= S.s5 && t < S.s6) {
    const u = (t - S.s5) * TURN_K;
    out.push(<Route key="r1" u={u} op={ramp(u, 0.3, 0.3) * (1 - ramp(u, 4.7, 0.3))} />);
  }
  return <>{out}</>;
};

// ---------- tracked boxes (YOLO + ByteTrack on the shot, smoothed)
type Track = { t0: number; t1: number; dt: number; b: number[][] };
const TR = tracksV2 as unknown as { Cpan: { dt: number; p: number[][] }; B: Record<string, Track>; C: Record<string, Track>; Cpeople: { t0: number; t1: number; k: number[][] }[] };
const peopleAt = (u: number) => TR.Cpeople.filter((p) => u >= p.t0 && u <= p.t1).map((p) => { let best = p.k[0]; for (const k of p.k) if (Math.abs(k[0] - u) < Math.abs(best[0] - u)) best = k; return best.slice(1); });
const boxAt = (tr: Track, u: number) => {
  const f = Math.max(0, Math.min(tr.b.length - 1, u / tr.dt)); const i = Math.floor(f), k = f - i;
  const a = tr.b[i], b = tr.b[Math.min(i + 1, tr.b.length - 1)];
  return a.map((v, j) => v + (b[j] - v) * k);
};
const TrackBox: React.FC<{ tr: Track; u: number; label: string; op: number; hero?: boolean; small?: boolean }> = ({ tr, u, label, op, hero, small }) => {
  if (op <= 0.001 || u < tr.t0 || u > tr.t1 + 0.1) return null;
  const [x0, y0, x1, y1] = boxAt(tr, u); const pad = (hero ? 10 : 6) + 3 * Math.sin(u * 3.1 + x0 * 0.01);
  const L = Math.min(34, (x1 - x0) / 3) * (1 + 0.15 * Math.sin(u * 4.2 + y0 * 0.02)), col = CY, sw = hero ? 5 : 3;
  const seed = Math.round(x0 * 7 + y0 * 3) % 97, conf = 88 + (seed % 9) + Math.round(1.5 * Math.sin(u * 6 + seed)), tid = String(10 + (seed % 80)).padStart(2, "0");
  const X0 = x0 - pad, Y0 = y0 - pad, X1 = x1 + pad, Y1 = y1 + pad;
  const corners = [[X0, Y0, 1, 1], [X1, Y0, -1, 1], [X0, Y1, 1, -1], [X1, Y1, -1, -1]];
  const fs = hero ? 34 : small ? 22 : 26;
  const labelLeft = Math.max(20, Math.min(X0, W - 20 - label.length * fs * 0.68));
  return (
    <div style={{ position: "absolute", inset: 0, opacity: op }}>
      <svg width={W} height={H} style={{ position: "absolute", filter: "drop-shadow(0 0 6px rgba(80,220,255,0.55))" }}>
        <rect x={X0} y={Y0} width={X1 - X0} height={Y1 - Y0} fill={hero ? "rgba(80,220,255,0.10)" : "rgba(80,220,255,0.04)"} stroke={col} strokeOpacity={0.3} strokeWidth={1.2} />
        {corners.map(([cx, cy, dx, dy], i) => <polyline key={i} points={`${cx},${cy + dy * L} ${cx},${cy} ${cx + dx * L},${cy}`} fill="none" stroke={col} strokeWidth={sw} strokeLinecap="round" />)}
        {/* tracking reticle at the centre of the object */}
        {(() => { const mx = (X0 + X1) / 2, my = (Y0 + Y1) / 2, r = 5 + 1.5 * Math.sin(u * 5 + seed); return <g opacity={0.85}><circle cx={mx} cy={my} r={r} fill="none" stroke={col} strokeWidth={1.5} /><circle cx={mx} cy={my} r={1.8} fill={col} />{[[-1, 0], [1, 0], [0, -1], [0, 1]].map(([a, b], i) => <line key={i} x1={mx + a * (r + 3)} y1={my + b * (r + 3)} x2={mx + a * (r + 9)} y2={my + b * (r + 9)} stroke={col} strokeWidth={1.5} />)}</g>; })()}
        {/* scan tick sweeping down the box edge */}
        {(() => { const yy = Y0 + ((u * 0.9 + seed * 0.01) % 1) * (Y1 - Y0); return <line x1={X0} x2={X1} y1={yy} y2={yy} stroke={col} strokeOpacity={0.22} strokeWidth={1} />; })()}
      </svg>
      <div style={{ position: "absolute", left: labelLeft, top: Math.max(575, Y0 - fs - (hero ? 34 : 22)), fontFamily: "Inter", fontWeight: 700, fontSize: fs, letterSpacing: 1.2,
        color: hero ? "#031018" : "#eef3f8", background: hero ? CY : "rgba(8,12,18,0.75)", padding: hero ? "8px 16px" : "4px 10px", borderRadius: 8, whiteSpace: "nowrap",
        border: hero ? "none" : "1px solid rgba(80,220,255,0.5)" }}>{label}<span style={{ marginLeft: 10, opacity: 0.75, fontWeight: 600 }}>{conf}%</span></div>
      <div style={{ position: "absolute", left: X1 - 64, top: Y1 + 6, fontFamily: "Inter", fontWeight: 600, fontSize: 16, letterSpacing: 1, color: CY, opacity: 0.8 }}>ID {tid}</div>
    </div>
  );
};

// ---------- planned route, anchored to the tracked Tesla
const Route: React.FC<{ u: number; op: number }> = ({ u, op }) => {
  if (op <= 0.001) return null;
  const tr = TR.C.tesla, uu = Math.min(u, tr.t1);
  const ctr = (v: number) => { const b = boxAt(tr, Math.max(0, Math.min(tr.t1, v))); return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]; };
  const panAt = (v: number) => { const pp = TR.Cpan.p; const f = Math.max(0, Math.min(pp.length - 1, v / TR.Cpan.dt)); const i = Math.floor(f), k = f - i, q = pp[Math.min(i + 1, pp.length - 1)]; return [pp[i][0] + (q[0] - pp[i][0]) * k, pp[i][1] + (q[1] - pp[i][1]) * k]; };
  const b0 = boxAt(tr, 0), w = b0[2] - b0[0], carL = b0[3] - b0[1];
  // heading from the car's motion over the ground (screen motion minus camera pan)
  const hd = (v: number) => { const a1 = ctr(v - 0.45), a2 = ctr(v + 0.45), p1 = panAt(Math.max(0, v - 0.45)), p2 = panAt(Math.min(tr.t1, v + 0.45));
    const vx = a2[0] - a1[0] - (p2[0] - p1[0]), vy = a2[1] - a1[1] - (p2[1] - p1[1]); return Math.hypot(vx, vy) < 18 ? 0 : Math.max(0, Math.min(1.15, Math.atan2(vx, -vy))); };
  const th = (hd(uu - 0.2) + hd(uu) + hd(uu + 0.2)) / 3;
  const c = ctr(uu), dir = [Math.sin(th), -Math.cos(th)];
  const S0 = [c[0] + dir[0] * 0.44 * carL, c[1] + dir[1] * 0.44 * carL];
  const pan = panAt(uu), E = [(b0[0] + b0[2]) / 2 + 1.6 * w + pan[0], b0[1] + 0.06 * w - 1.04 * w + pan[1]];
  const D = Math.hypot(E[0] - S0[0], E[1] - S0[1]);
  const P = [S0, [S0[0] + dir[0] * 0.55 * D, S0[1] + dir[1] * 0.55 * D], [E[0] - 0.5 * D, E[1] + 0.03 * D], E];
  const bz = (s: number) => { const m = 1 - s; return [0, 1].map((k) => m * m * m * P[0][k] + 3 * m * m * s * P[1][k] + 3 * m * s * s * P[2][k] + s * s * s * P[3][k]); };
  const draw = ramp(u, 0.3, 1.3), N = 40, left: number[][] = [], right: number[][] = [], center: number[][] = [];
  for (let i = 0; i <= N; i++) {
    const s = (i / N) * draw; const p = bz(s), q = bz(Math.min(1, s + 0.01)), r = bz(Math.max(0, s - 0.01));
    let tx = q[0] - r[0], ty = q[1] - r[1]; const l = Math.hypot(tx, ty) || 1; tx /= l; ty /= l;
    let nx = -ty, ny = tx * 0.42; const nl = Math.hypot(nx, ny) || 1; nx /= nl; ny /= nl; // foreshortened ground normal
    const hw = 0.29 * w * (1 - 0.55 * s) * (Math.abs(ty) > 0.5 ? 1 : 0.6 + 0.4 * Math.abs(ty) * 2);
    left.push([p[0] + nx * hw, p[1] + ny * hw]); right.push([p[0] - nx * hw, p[1] - ny * hw]); center.push(p);
  }
  const quads = []; for (let i = 0; i < N; i++) {
    const s = i / N, a = Math.pow(1 - s * 0.85, 1.4) * (i < 3 ? i / 3 : 1);
    const pts = [left[i], left[i + 1], right[i + 1], right[i]].map((v) => v.join(",")).join(" ");
    quads.push(<polygon key={i} points={pts} fill="#2a86ff" fillOpacity={0.42 * a} stroke="#2a86ff" strokeOpacity={0.42 * a} strokeWidth={0.6} />);
  }
  const line = (arr: number[][]) => arr.map((v) => v.join(",")).join(" ");
  return (
    <div style={{ position: "absolute", inset: 0, opacity: op, mixBlendMode: "screen" }}>
      <svg width={W} height={H} style={{ position: "absolute", filter: "blur(1.2px)" }}>
        <defs><linearGradient id="fade" gradientUnits="userSpaceOnUse" x1={P[0][0]} y1={P[0][1]} x2={P[3][0]} y2={P[3][1]}>
          <stop offset="0" stopColor="#9fd2ff" stopOpacity={0.85} /><stop offset="1" stopColor="#9fd2ff" stopOpacity={0.05} /></linearGradient></defs>
        <mask id="ppl" maskUnits="userSpaceOnUse" x={0} y={0} width={W} height={H}><rect width={W} height={H} fill="white" />
          {peopleAt(u).map((b, i) => <rect key={i} x={b[0] - 6} y={b[1] - 6} width={b[2] - b[0] + 12} height={b[3] - b[1] + 12} rx={10} fill="black" />)}</mask>
        <g mask="url(#ppl)">{quads}
        <polyline points={line(left)} fill="none" stroke="url(#fade)" strokeWidth={2.5} />
        <polyline points={line(right)} fill="none" stroke="url(#fade)" strokeWidth={2.5} /></g>
      </svg>
    </div>
  );
};

// ---------- S3a: 8 cameras, field-of-view cones and a scan sweep over the clean overhead plate
const CONE_STYLE: string = "solid";
const CAR_C: [number, number] = [540, 1190];
type Cam = { id: string; g: "front" | "left" | "right" | "rear"; x: number; y: number; dir: number; half: number; len: number; ix: number; iy: number };
// dir in degrees from straight ahead (up), clockwise. ix/iy = icon offset so badges do not stack
const CAMS: Cam[] = [
  { id: "fn", g: "front", x: 540, y: 1046, dir: 0, half: 9, len: 1000, ix: 0, iy: -105 },
  { id: "fm", g: "front", x: 540, y: 1046, dir: 0, half: 24, len: 640, ix: -92, iy: -70 },
  { id: "fw", g: "front", x: 540, y: 1046, dir: 0, half: 62, len: 330, ix: 92, iy: -70 },
  { id: "bl", g: "left", x: 436, y: 1190, dir: -78, half: 42, len: 400, ix: -84, iy: 14 },
  { id: "br", g: "right", x: 644, y: 1190, dir: 78, half: 42, len: 400, ix: 84, iy: 14 },
  { id: "rl", g: "left", x: 440, y: 1078, dir: -152, half: 28, len: 460, ix: -84, iy: -30 },
  { id: "rr", g: "right", x: 640, y: 1078, dir: 152, half: 28, len: 460, ix: 84, iy: -30 },
  { id: "rc", g: "rear", x: 540, y: 1404, dir: 180, half: 36, len: 460, ix: 0, iy: 82 },
];
const GROUPS: { g: Cam["g"]; a: number; b: number; title: string; sub: string }[] = [
  { g: "front", a: 0.6, b: 1.3, title: "FRONT", sub: "3 CAMERAS · UP TO 250 M" },
  { g: "right", a: 1.3, b: 2.0, title: "RIGHT SIDE", sub: "2 CAMERAS · BLIND SPOT" },
  { g: "left", a: 2.0, b: 2.7, title: "LEFT SIDE", sub: "2 CAMERAS · BLIND SPOT" },
  { g: "rear", a: 2.7, b: 3.25, title: "REAR", sub: "1 CAMERA · BEHIND" },
];
const rad = (d: number) => (d * Math.PI) / 180;
const conePath = (c: Cam, k: number) => {
  const L = c.len * k, n = 18; let d = `M ${c.x} ${c.y}`;
  for (let i = 0; i <= n; i++) { const a = rad(c.dir - c.half + (2 * c.half * i) / n); d += ` L ${c.x + Math.sin(a) * L} ${c.y - Math.cos(a) * L}`; }
  return d + " Z";
};
const CamIcon: React.FC<{ x: number; y: number; op: number; hot: number; pop: number }> = ({ x, y, op, hot, pop }) => {
  if (op <= 0.001) return null;
  const s = 1.45 * (0.6 + 0.4 * ease(pop)) + 0.12 * Math.max(0, 1 - Math.abs(pop - 0.8) * 4);
  return (
    <g opacity={op} transform={`translate(${x} ${y}) scale(${s})`}>
      <circle r={30 + 22 * pop} fill="none" stroke={CY} strokeOpacity={0.5 * (1 - pop)} strokeWidth={2} />
      <rect x={-21} y={-17} width={42} height={34} rx={10} fill="rgba(6,14,22,0.88)" stroke={CY} strokeOpacity={0.55 + 0.45 * hot} strokeWidth={2} />
      <rect x={-12} y={-7} width={17} height={14} rx={3} fill="none" stroke={hot > 0.5 ? CY : "#dff6ff"} strokeWidth={2.2} />
      <path d="M 5 -3 L 12 -7 L 12 7 L 5 3 Z" fill={hot > 0.5 ? CY : "#dff6ff"} />
      <circle cx={-3.5} cy={0} r={2.6} fill={hot > 0.5 ? CY : "#dff6ff"} />
    </g>
  );
};
const CamScene: React.FC<{ u: number }> = ({ u }) => {
  const z = 1 + 0.18 * ease(u / 3.5);
  const focus = (g: Cam["g"]) => { const G = GROUPS.find((x) => x.g === g)!; return ramp(u, G.a, 0.25) * (1 - ramp(u, G.b, 0.25)); };
  const anyFocus = ramp(u, 0.6, 0.25);
  const scanR = 120 + 900 * ease((u - 0.35) / 1.2), ringOp = (1 - ramp(u, 1.2, 0.5)) * ramp(u, 0.3, 0.1);
  const flash = ramp(u, 3.2, 0.3);
  const grp = GROUPS.find((G) => u >= G.a - 0.05 && u < G.b + 0.2);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: `${CAR_C[0]}px ${CAR_C[1]}px` }}>
        <AbsoluteFill style={{ filter: "brightness(0.9) contrast(1.1)" }}><ScrollRoad name="real" o={ROAD_V * u} /></AbsoluteFill>
        {/* ground dot grid, lit only inside the scan */}
        <AbsoluteFill style={{ backgroundImage: "radial-gradient(rgba(120,225,255,0.55) 1.3px, transparent 1.6px)", backgroundSize: "36px 36px", backgroundPosition: `18px ${22 + ROAD_V * u}px`,
          WebkitMaskImage: `radial-gradient(circle at ${CAR_C[0]}px ${CAR_C[1]}px, rgba(0,0,0,0.75) 0px, rgba(0,0,0,0.25) ${Math.max(10, scanR * 0.55)}px, transparent ${scanR}px)`, opacity: 0.55 * ramp(u, 0.5, 0.4) * (1 - flash) }} />
        <svg width={W} height={H} style={{ position: "absolute", mixBlendMode: "screen" }}>
          <defs>
            {CAMS.map((c) => (
              <radialGradient key={c.id} id={`cg_${c.id}`} gradientUnits="userSpaceOnUse" cx={c.x} cy={c.y} r={c.len}>
                <stop offset="0" stopColor={CY} stopOpacity={0.55} /><stop offset="0.55" stopColor={CY} stopOpacity={0.16} /><stop offset="1" stopColor={CY} stopOpacity={0} />
              </radialGradient>
            ))}
            {CAMS.map((c) => (
              <radialGradient key={"rl" + c.id} id={`rl_${c.id}`} gradientUnits="userSpaceOnUse" cx={c.x} cy={c.y} r={c.len}>
                <stop offset="0" stopColor="#9eeaff" stopOpacity={1} /><stop offset="0.6" stopColor="#2aa8ff" stopOpacity={0.6} /><stop offset="1" stopColor="#1a7dff" stopOpacity={0} />
              </radialGradient>
            ))}
            {CAMS.map((c) => (
              <radialGradient key={"cs" + c.id} id={`cs_${c.id}`} gradientUnits="userSpaceOnUse" cx={c.x} cy={c.y} r={c.len}>
                <stop offset="0" stopColor="#3cc8ff" stopOpacity={0.62} /><stop offset="0.7" stopColor="#1e8cff" stopOpacity={0.42} /><stop offset="1" stopColor="#1e6cff" stopOpacity={0.12} />
              </radialGradient>
            ))}
            <radialGradient id="sweepFade" gradientUnits="userSpaceOnUse" cx={CAR_C[0]} cy={CAR_C[1]} r={760}>
              <stop offset="0.12" stopColor={CY} stopOpacity={0.0} /><stop offset="0.2" stopColor={CY} stopOpacity={0.5} /><stop offset="1" stopColor={CY} stopOpacity={0} />
            </radialGradient>
          </defs>
          {/* field-of-view cones */}
          {CAMS.map((c, i) => {
            const grow = ease((u - 0.45 - i * 0.04) / 0.6); if (grow <= 0) return null;
            const f = focus(c.g), dim = 1 - 0.72 * anyFocus * (1 - f);
            return (
              <g key={c.id} opacity={dim * (1 - flash)}>
                {CONE_STYLE === "current" && <>
                <path d={conePath(c, grow)} fill={`url(#cg_${c.id})`} />
                {f > 0.01 && <path d={conePath(c, grow)} fill={`url(#cg_${c.id})`} opacity={(c.g === "rear" ? 1.8 : 0.9) * f * (0.85 + 0.15 * Math.sin(u * 9))} />}
                {f > 0.01 && c.g === "rear" && <path d={conePath(c, grow)} fill={`url(#cg_${c.id})`} opacity={0.8 * f} />}
                <path d={conePath(c, grow)} fill="none" stroke={CY} strokeOpacity={0.25 + 0.5 * f} strokeWidth={1.5 + 0.8 * f} strokeDasharray="2 7" />
                </>}
                {CONE_STYLE === "rays" && (() => {
                  const L = c.len * grow, n = Math.max(9, Math.round(c.half / 2.2)), out: React.ReactNode[] = [];
                  for (let r = 0; r <= n; r++) {
                    const a = rad(c.dir - c.half + (2 * c.half * r) / n), edge = r === 0 || r === n;
                    const x2 = c.x + Math.sin(a) * L, y2 = c.y - Math.cos(a) * L;
                    out.push(<line key={r} x1={c.x} y1={c.y} x2={x2} y2={y2} stroke={`url(#rl_${c.id})`} strokeWidth={edge ? 2.6 : 1.3} strokeOpacity={(edge ? 1 : 0.55 + 0.35 * f) * (0.55 + 0.45 * f)} />);
                    const p = ((u * 0.9 + r * 0.137) % 1);
                    out.push(<line key={"s" + r} x1={c.x + Math.sin(a) * L * p} y1={c.y - Math.cos(a) * L * p} x2={c.x + Math.sin(a) * L * Math.min(1, p + 0.07)} y2={c.y - Math.cos(a) * L * Math.min(1, p + 0.07)} stroke="#c8f6ff" strokeWidth={2.6} strokeLinecap="round" strokeOpacity={(1 - p) * (0.35 + 0.65 * f)} />);
                  }
                  return <g>{out}</g>;
                })()}
                {CONE_STYLE === "solid" && <>
                  <path d={conePath(c, grow)} fill={`url(#cs_${c.id})`} fillOpacity={0.55 + 0.45 * f} />
                  <path d={conePath(c, grow)} fill="none" stroke="#5fd4ff" strokeOpacity={0.5 + 0.5 * f} strokeWidth={2 + 1.2 * f} strokeLinejoin="round" />
                </>}
              </g>
            );
          })}
          {/* scan pulse ring */}
          {ringOp > 0 && <circle cx={CAR_C[0]} cy={CAR_C[1]} r={scanR} fill="none" stroke={CY} strokeOpacity={0.6 * ringOp} strokeWidth={3} />}
          {/* camera badges, with a hairline to the real mount point */}
          {CAMS.map((c, i) => {
            const pop = ramp(u, 0.15 + i * 0.06, 0.3); const f = focus(c.g);
            const op = pop * (1 - 0.45 * anyFocus * (1 - f)) * (1 - flash);
            return (
              <g key={"i" + c.id}>
                <circle cx={c.x} cy={c.y} r={4} fill={CY} opacity={op} />
                <line x1={c.x} y1={c.y} x2={c.x + c.ix * 0.7} y2={c.y + c.iy * 0.7} stroke={CY} strokeOpacity={0.6 * op} strokeWidth={1.5} />
                <CamIcon x={c.x + c.ix} y={c.y + c.iy} op={op} hot={f} pop={pop} />
              </g>
            );
          })}
        </svg>
      </AbsoluteFill>
      {/* one group label at a time, screen space, under the caption */}
      {grp && (() => {
        const o = ramp(u, grp.a, 0.25) * (1 - ramp(u, grp.b, 0.2)) * (1 - flash);
        return (
          <div style={{ position: "absolute", top: 470 + 14 * (1 - ramp(u, grp.a, 0.3)), width: W, textAlign: "center", opacity: o }}>
            <div style={{ display: "inline-block", padding: "12px 26px", borderRadius: 14, background: "rgba(6,12,18,0.78)", border: "1.5px solid rgba(80,220,255,0.6)" }}>
              <div style={{ fontFamily: "Inter", fontWeight: 700, fontSize: 46, letterSpacing: 3, color: CY, lineHeight: 1.05 }}>{grp.title}</div>
              <div style={{ fontFamily: "Inter", fontWeight: 600, fontSize: 25, letterSpacing: 2, color: "#eef3f8", marginTop: 6 }}>{grp.sub}</div>
            </div>
          </div>
        );
      })()}
      <AbsoluteFill style={{ background: "#ebf8ff", opacity: 0.9 * flash }} />
    </AbsoluteFill>
  );
};

// ---------- overhead: car stays fixed, the road scrolls under it (mirror-tiled clean strip)
const ROAD_V = 520, SH = 1260;
const ScrollRoad: React.FC<{ name: "real" | "digital"; o: number }> = ({ name, o }) => {
  const off = ((o % (2 * SH)) + 2 * SH) % (2 * SH);
  const tiles: React.ReactNode[] = [];
  for (let k = -4; k <= 2; k++) {
    const y = 660 + off + k * SH; if (y >= H + 300 || y + SH <= -300) continue;
    const flip = ((k % 2) + 2) % 2 === 1;
    tiles.push(<Img key={k} src={staticFile(`strip_${name}.png`)} style={{ position: "absolute", left: 0, top: y, width: W, height: SH + 1, transform: flip ? "scaleY(-1)" : undefined }} />);
  }
  return (
    <AbsoluteFill>
      {tiles}
      <Img src={staticFile(`light_${name}.png`)} style={{ position: "absolute", width: W, height: H, mixBlendMode: "screen" }} />
      <Img src={staticFile(`car_${name}.png`)} style={{ position: "absolute", width: W, height: H }} />
    </AbsoluteFill>
  );
};

// ---------- scene 6: AI view from the sky, car fixed, world streaming past
const AIScene: React.FC<{ u: number }> = ({ u }) => {
  const z = 1.45 - 0.45 * ease(u / 6);
  const o = 470 * u;
  const real = ramp(u, 1.7, 0.9) * (1 - ramp(u, 3.9, 0.9));
  const ov = ramp(u, 0.15, 0.4) * (1 - real);
  const boxes: React.ReactNode[] = [];
  const LANES = [[300, 400, 0], [685, 785, 520], [300, 400, 1150], [685, 785, 1650]];
  LANES.forEach(([x0, x1, ph], i) => {
    const y = ((660 + ph + o) % 2400) - 300;
    // x-ray version of the 3D car model from the car screen, in place of the old blocks
    boxes.push(<image key={i} href={staticFile("xray_car.png")} x={(x0 + x1) / 2 - 70} y={y + 75 - 140} width={140} height={280} preserveAspectRatio="xMidYMid meet" />);
    boxes.push(<circle key={"d" + i} cx={x0 - 40} cy={y + 75} r={7} fill={CY} opacity={0.8} />);
  });
  return (
    <AbsoluteFill style={{ filter: "brightness(1.0) contrast(1.1) saturate(1.08)" }}>
      <AbsoluteFill style={{ transform: `translateY(-120px) scale(${z})`, transformOrigin: "540px 1000px" }}>
        <ScrollRoad name="digital" o={o} />
        <AbsoluteFill style={{ opacity: real }}><ScrollRoad name="real" o={o} /></AbsoluteFill>
        <svg width={W} height={H} style={{ position: "absolute", opacity: ov }}>
          <defs>
            <linearGradient id="aiPath" x1="0" y1="900" x2="0" y2="120" gradientUnits="userSpaceOnUse">
              <stop offset="0" stopColor="#7fe9ff" stopOpacity={0.95} /><stop offset="1" stopColor="#2a86ff" stopOpacity={0} />
            </linearGradient>
          </defs>
          {boxes}
          <path d="M 540 892 L 540 120" stroke="url(#aiPath)" strokeWidth={30} strokeLinecap="round" opacity={0.28} style={{ filter: "blur(8px)" }} />
          <path d="M 540 892 L 540 120" stroke="url(#aiPath)" strokeWidth={9} strokeLinecap="round" />
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- in-car screen: clean Tesla-style visualization (vector, crisp at any size)
const ScreenUI: React.FC<{ w: number; h: number; u: number }> = ({ w, h, u }) => {
  const s = w / 426, cx = w / 2, hy = Math.min(h * 0.16, 60 * s + h * 0.08);
  const egoY = h * 0.87, f = 400 * s, fh = (egoY - hy) * 8;
  const P = (X: number, Z: number) => [cx + (f * X) / Z, hy + fh / Z];
  const Hm = (Z: number, hgt: number) => (f * hgt) / Z * 0.55;
  const quad = (X0: number, X1: number, Z0: number, Z1: number) => { const a = P(X0, Z0), b = P(X1, Z0), c = P(X1, Z1), d = P(X0, Z1); return `${a[0]},${a[1]} ${b[0]},${b[1]} ${c[0]},${c[1]} ${d[0]},${d[1]}`; };
  const v = 10.5; const off = (u * v) % 9;
  const car = (X: number, Z: number, col: string, top: string, key: string, len = 4.6, wd = 1.95) => {
    if (Z < 5.2 || Z > 90) return null;
    const hz = (zz: number) => Hm(zz, 1.45);
    const r0 = P(X - wd / 2, Z), r1 = P(X + wd / 2, Z), f0 = P(X - wd / 2, Z + len), f1 = P(X + wd / 2, Z + len);
    const up = (q: number[], zz: number, sx: number) => [cx + (q[0] - cx) * 1 + sx, q[1] - hz(zz)];
    const t0 = up(P(X - wd * 0.4, Z + 0.3), Z, 0), t1 = up(P(X + wd * 0.4, Z + 0.3), Z, 0), t2 = up(P(X + wd * 0.4, Z + len - 0.6), Z + len, 0), t3 = up(P(X - wd * 0.4, Z + len - 0.6), Z + len, 0);
    const g0 = up(P(X - wd * 0.33, Z + 0.9), Z, 0), g1 = up(P(X + wd * 0.33, Z + 0.9), Z, 0), g2 = up(P(X + wd * 0.33, Z + len - 1.3), Z + len, 0), g3 = up(P(X - wd * 0.33, Z + len - 1.3), Z + len, 0);
    const sw = Math.max(1, (f * 0.25) / Z);
    return (
      <g key={key} strokeLinejoin="round">
        <ellipse cx={(r0[0] + r1[0]) / 2} cy={(r0[1] + f0[1]) / 2 + 2 * s} rx={(r1[0] - r0[0]) * 0.62} ry={Math.max(2, (r0[1] - f0[1]) * 0.7)} fill="rgba(0,0,0,0.3)" />
        <polygon points={`${r0[0]},${r0[1]} ${r1[0]},${r1[1]} ${f1[0]},${f1[1]} ${f0[0]},${f0[1]}`} fill={col} stroke={col} strokeWidth={sw} />
        <polygon points={`${r0[0]},${r0[1]} ${r1[0]},${r1[1]} ${t1[0]},${t1[1]} ${t0[0]},${t0[1]}`} fill={col} stroke={col} strokeWidth={sw} />
        <polygon points={`${t0[0]},${t0[1]} ${t1[0]},${t1[1]} ${t2[0]},${t2[1]} ${t3[0]},${t3[1]}`} fill={top} stroke={top} strokeWidth={sw} />
        <polygon points={`${g0[0]},${g0[1]} ${g1[0]},${g1[1]} ${g2[0]},${g2[1]} ${g3[0]},${g3[1]}`} fill="rgba(30,36,46,0.75)" />
      </g>
    );
  };
  const ped = (X: number, Z: number) => {
    if (Z < 5.5 || Z > 90) return null;
    const b = P(X, Z), ht = (f * 1.75) / Z * 0.75, wd = Math.max(2, (f * 0.5) / Z);
    return (
      <g key="ped">
        <ellipse cx={b[0]} cy={b[1]} rx={wd * 0.9} ry={wd * 0.3} fill="rgba(0,0,0,0.45)" />
        <rect x={b[0] - wd / 2} y={b[1] - ht * 0.8} width={wd} height={ht * 0.62} rx={wd / 2} fill="#b9c0ca" />
        <circle cx={b[0]} cy={b[1] - ht * 0.88} r={wd * 0.42} fill="#d5dae1" />
      </g>
    );
  };
  const dashes: React.ReactNode[] = [];
  for (let k = 0; k < 22; k++) {
    const z0 = 6 + k * 9 - off, z1 = z0 + 3; if (z1 < 5.5) continue;
    for (const X of [-1.8, 1.8]) dashes.push(<polygon key={`${k}_${X}`} points={quad(X - 0.08, X + 0.08, Math.max(5.5, z0), z1)} fill="rgba(215,222,232,0.75)" />);
  }
  const objs: [number, React.ReactNode][] = [
    [22 + 2.5 * Math.sin(u * 0.9), car(0, 22 + 2.5 * Math.sin(u * 0.9), "#7d848f", "#9aa1ab", "lead")],
    [30 - 4.2 * u, car(-3.6, 30 - 4.2 * u, "#7d848f", "#9aa1ab", "left")],
    [52 - 8 * u, car(3.6, 52 - 8 * u, "#6f7680", "#8e959f", "right", 6.5, 2.3)],
    [46 - v * u, ped(6.9 - 0.3 * u, 46 - v * u)],
  ];
  objs.sort((a, b) => b[0] - a[0]);
  const pz0 = 12.9, pz1 = 75;
  const pa = P(0, pz0), pb = P(0, pz1);
  return (
    <svg width={w} height={h} style={{ position: "absolute", left: 0, top: 0, display: "block" }}>
      <defs>
        <linearGradient id="scrBg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#171b22" /><stop offset="1" stopColor="#0b0e13" /></linearGradient>
        <linearGradient id="pathG" gradientUnits="userSpaceOnUse" x1="0" y1={pa[1]} x2="0" y2={pb[1]}>
          <stop offset="0" stopColor="#3b78ff" stopOpacity={0.95} /><stop offset="0.7" stopColor="#3b78ff" stopOpacity={0.5} /><stop offset="1" stopColor="#3b78ff" stopOpacity={0} />
        </linearGradient>
        <radialGradient id="roadFade" cx="0.5" cy="0.15" r="0.6"><stop offset="0" stopColor="#0b0e13" stopOpacity={1} /><stop offset="1" stopColor="#0b0e13" stopOpacity={0} /></radialGradient>
      </defs>
      <rect width={w} height={h} fill="url(#scrBg)" />
      <polygon points={quad(-5.4, 5.4, 5.5, 160)} fill="#1d222a" />
      <polygon points={quad(-5.55, -5.4, 5.5, 160)} fill="rgba(200,208,218,0.55)" />
      <polygon points={quad(5.4, 5.55, 5.5, 160)} fill="rgba(200,208,218,0.55)" />
      <polygon points={quad(-8.2, -8.1, 5.5, 160)} fill="rgba(200,208,218,0.18)" />
      <polygon points={quad(8.1, 8.2, 5.5, 160)} fill="rgba(200,208,218,0.18)" />
      {dashes}
      <polygon points={quad(-0.95, 0.95, pz0, pz1)} fill="url(#pathG)" />
      <polygon points={quad(-1.15, 1.15, pz0, pz1)} fill="url(#pathG)" opacity={0.35} style={{ filter: `blur(${3 * s}px)` }} />
      {objs.map((o) => o[1])}
      {car(0, 8.2, "#c9ced6", "#f2f4f7", "ego")}
      <rect width={w} height={hy + 12 * s} fill="url(#scrBg)" opacity={0.0} />
      <rect y={0} width={w} height={hy * 1.25} fill="url(#roadFade)" />
      <text x={14 * s} y={34 * s} fill="#f4f6f8" fontFamily="Inter" fontWeight={700} fontSize={30 * s}>38</text>
      <text x={15 * s} y={46 * s} fill="#8e96a1" fontFamily="Inter" fontWeight={600} fontSize={8.5 * s} letterSpacing={1 * s}>KM/H</text>
      <g transform={`translate(${70 * s} ${24 * s})`}>
        <circle r={8 * s} fill="none" stroke="#3b78ff" strokeWidth={2 * s} />
        <circle r={2.4 * s} fill="#3b78ff" />
        <path d={`M ${-8 * s} 0 L ${8 * s} 0 M 0 ${2 * s} L 0 ${8 * s}`} stroke="#3b78ff" strokeWidth={2 * s} />
      </g>
      <text x={w - 14 * s} y={22 * s} textAnchor="end" fill="#8e96a1" fontFamily="Inter" fontWeight={600} fontSize={9 * s}>21:08</text>
      <text x={w - 14 * s} y={36 * s} textAnchor="end" fill={CY} fontFamily="Inter" fontWeight={600} fontSize={8 * s} letterSpacing={1.2 * s} opacity={0.7 + 0.3 * Math.sin(u * 5)}>● AI VIEW · LIVE</text>
    </svg>
  );
};

const SCR = { x0: 331, y0: 820, x1: 757, y1: 1081 };
const InCarScene: React.FC<{ u: number }> = ({ u }) => {
  const shake = 1 - ramp(u, 3.6, 0.5); const jx = shake * (1.1 * Math.sin(u * 31) + 0.6 * Math.sin(u * 53 + 2)), jy = shake * (1.3 * Math.sin(u * 27 + 1) + 0.7 * Math.sin(u * 61));
  const D = S.s4 - S.s3b, e = ramp(u, D, 0.5); // e: detection footage opening out of the screen
  const k = 1 + 0.025 * Math.min(u, D) + 1.3 * ease((u - 2.5) / 1.9) + 0.9 * e;
  const O = [544, 950], VP = [536, 638];
  const per = 1.45, Z = 1.32, p1 = (u / per) % 1, p2 = (p1 + 0.5) % 1;
  const tr = (x: number, y: number) => [O[0] + (x - O[0]) * k + jx, O[1] + (y - O[1]) * k + jy];
  const [ax, ay] = tr(SCR.x0, SCR.y0), [bx, by] = tr(SCR.x1, SCR.y1);
  const hx0 = ax * (1 - e), hy0 = ay * (1 - e), hx1 = bx + (W - bx) * e, hy1 = by + (H - by) * e;
  const clip = e > 0 ? `path(evenodd, "M0 0 H${W} V${H} H0 Z M${hx0} ${hy0} H${hx1} V${hy1} H${hx0} Z")` : undefined;
  // lane dashes streaming toward us on the real road outside
  const off = (u * 12) % 9; const dl: React.ReactNode[] = [];
  for (let i = 0; i < 18; i++) {
    const z0 = 5.6 + i * 9 - off, z1 = z0 + 3.2; if (z1 < 5.6) continue;
    const yA = VP[1] + 930 / Math.max(5.6, z0), yB = VP[1] + 930 / z1;
    for (const kk of [-0.62, 0.845]) {
      const wA = 0.045 * (yA - VP[1]), wB = 0.045 * (yB - VP[1]);
      const xA = VP[0] + (yA - VP[1]) * kk, xB = VP[0] + (yB - VP[1]) * kk;
      dl.push(<polygon key={`${i}_${kk}`} points={`${xA - wA},${yA} ${xA + wA},${yA} ${xB + wB},${yB} ${xB - wB},${yB}`} fill="#eef3f8" opacity={0.5} />);
    }
  }
  const fadeIn = 1 - ramp(u, 0, 0.35);
  const glow = ramp(u, D - 0.25, 0.2) * (1 - e);
  return (
    <AbsoluteFill style={{ background: e > 0 ? undefined : "#000", clipPath: clip }}>
      <AbsoluteFill style={{ transform: `translate(${jx}px, ${jy}px) scale(${k})`, transformOrigin: `${O[0]}px ${O[1]}px` }}>
        <AbsoluteFill style={{ overflow: "hidden" }}>
          <Img src={staticFile("cabin_outside.png")} style={{ position: "absolute", width: W, height: H, transform: `scale(${Math.pow(Z, p1)})`, transformOrigin: `${VP[0]}px ${VP[1]}px` }} />
          <Img src={staticFile("cabin_outside.png")} style={{ position: "absolute", width: W, height: H, transform: `scale(${Math.pow(Z, p2)})`, transformOrigin: `${VP[0]}px ${VP[1]}px`, opacity: Math.pow(Math.sin(Math.PI * p2), 2) }} />
          <svg width={W} height={H} style={{ position: "absolute", filter: "blur(0.8px)", mixBlendMode: "screen" }}>{dl}</svg>
          {/* faint reflection of the screen on the glass */}
          <div style={{ position: "absolute", left: SCR.x0 + 20, top: 640, width: SCR.x1 - SCR.x0 - 40, height: 150, overflow: "hidden", opacity: 0.1, filter: "blur(3px)", transform: "scaleY(-1)", mixBlendMode: "screen" }}>
            <ScreenUI w={SCR.x1 - SCR.x0 - 40} h={150} u={u} />
          </div>
        </AbsoluteFill>
        <Img src={staticFile("cabin_front.png")} style={{ position: "absolute", width: W, height: H }} />
        {/* screen light spilling on the dashboard */}
        <AbsoluteFill style={{ mixBlendMode: "screen", background: "radial-gradient(ellipse 360px 120px at 544px 812px, rgba(90,140,255,0.28), rgba(90,140,255,0) 100%), radial-gradient(ellipse 520px 330px at 544px 980px, rgba(70,110,230,0.16), rgba(70,110,230,0) 100%)" }} />
      </AbsoluteFill>
      {u < D && (
        <div style={{ position: "absolute", left: ax, top: ay, width: bx - ax, height: by - ay, borderRadius: 7 * k, overflow: "hidden", boxShadow: `0 0 ${24 + 40 * glow}px rgba(80,130,255,${0.35 + 0.4 * glow})` }}>
          <div style={{ position: "absolute", width: 426, height: 261, transform: `scale(${(bx - ax) / 426})`, transformOrigin: "0 0" }}><ScreenUI w={426} h={261} u={u} /></div>
          <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 60%, rgba(190,225,255,0.95), rgba(70,130,255,0.7))", opacity: glow }} />
        </div>
      )}
      {e > 0 && <svg width={W} height={H} style={{ position: "absolute" }}><rect x={hx0} y={hy0} width={hx1 - hx0} height={hy1 - hy0} rx={7 * k * (1 - e)} fill="none" stroke="#5b8cf0" strokeWidth={3} opacity={0.9 * (1 - e)} /></svg>}
      <AbsoluteFill style={{ background: "#ebf8ff", opacity: 0.85 * fadeIn }} />
    </AbsoluteFill>
  );
};

// ---------- in-car: keep the original screen video, make the world outside the windshield drive past
const clipZoom = (n: number) => { const x = Math.max(0, Math.min(139, n)); return -6.05658e-7 * x * x * x + 1.28316e-4 * x * x - 2.98495e-5 * x + 1.000588; };
const WindshieldMotion: React.FC<{ u: number }> = ({ u }) => {
  const s = clipZoom(u * 30), C = [550.4, 930.4], VP = [536, 638];
  const op = ramp(u, 0.12, 0.3) * (1 - ramp(u, 3.9, 0.35));
  if (op <= 0) return null;
  const per = 1.45, Z = 1.32, p1 = (u / per) % 1, p2 = (p1 + 0.5) % 1;
  const off = (u * 12) % 9; const dl: React.ReactNode[] = [];
  for (let i = 0; i < 18; i++) {
    const z0 = 5.6 + i * 9 - off, z1 = z0 + 3.2; if (z1 < 5.6) continue;
    const yA = VP[1] + 930 / Math.max(5.6, z0), yB = VP[1] + 930 / z1;
    for (const kk of [-0.62, 0.845]) {
      const wA = 0.045 * (yA - VP[1]), wB = 0.045 * (yB - VP[1]);
      const xA = VP[0] + (yA - VP[1]) * kk, xB = VP[0] + (yB - VP[1]) * kk;
      dl.push(<polygon key={`${i}_${kk}`} points={`${xA - wA},${yA} ${xA + wA},${yA} ${xB + wB},${yB} ${xB - wB},${yB}`} fill="#eef3f8" opacity={0.5} />);
    }
  }
  const mask = `url(${staticFile("win_mask.png")})`;
  return (
    <AbsoluteFill style={{ opacity: op, transform: `translate(${C[0] * (1 - s)}px, ${C[1] * (1 - s)}px) scale(${s})`, transformOrigin: "0 0" }}>
      <AbsoluteFill style={{ overflow: "hidden", WebkitMaskImage: mask, maskImage: mask, WebkitMaskSize: `${W}px ${H}px`, maskSize: `${W}px ${H}px` } as React.CSSProperties}>
        <Img src={staticFile("cabin_outside.png")} style={{ position: "absolute", width: W, height: H, transform: `scale(${Math.pow(Z, p1)})`, transformOrigin: `${VP[0]}px ${VP[1]}px` }} />
        <Img src={staticFile("cabin_outside.png")} style={{ position: "absolute", width: W, height: H, transform: `scale(${Math.pow(Z, p2)})`, transformOrigin: `${VP[0]}px ${VP[1]}px`, opacity: Math.pow(Math.sin(Math.PI * p2), 2) }} />
        <svg width={W} height={H} style={{ position: "absolute", filter: "blur(0.8px)", mixBlendMode: "screen" }}>{dl}</svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- in-car overlay: 8 camera feeds -> AI detects objects -> one 3D view on the screen
const FEEDS = feedsJson as { label: string; boxes: (number | string)[][] }[];
const BOXC: Record<string, string> = { CAR: CY, BUS: CY, TRUCK: CY, PERSON: "#ffc94d", LIGHT: "#7dff9a" };
const FeedsOverlay: React.FC<{ u: number }> = ({ u }) => {
  const out = 1 - ramp(u, 3.65, 0.3);
  if (u < 0.15 || out <= 0) return null;
  const TW = 226, TH = 127, G = 10, X0 = 73, Y0 = 368;
  const step = u < 1.2 ? 0 : u < 2.3 ? 1 : 2;
  const titles = ["1 · CAMERAS CAPTURE THE WORLD", "2 · AI DETECTS EVERY OBJECT", "3 · BUILDS ONE 3D VIEW"];
  const scanX = X0 - 20 + (4 * TW + 3 * G + 40) * ease((u - 1.2) / 0.7), scanOp = ramp(u, 1.2, 0.1) * (1 - ramp(u, 1.9, 0.15));
  const dimT = 1 - 0.4 * ramp(u, 2.4, 0.4);
  // screen rect in frame space (follows the clip's own push-in)
  const sz = clipZoom(u * 30), sx = (x: number) => 550.4 + (x - 550.4) * sz, sy = (y: number) => 930.4 + (y - 930.4) * sz;
  const scr = { x0: sx(331), y0: sy(820), x1: sx(757), y1: sy(1081) };
  const gs = 1 - 0.24 * ramp(u, 2.25, 0.4); const gx = (x: number) => 540 + (x - 540) * gs, gy = (y: number) => Y0 + (y - Y0) * gs;
  const netY = 638, NL = 5, NN = [6, 8, 8, 6, 3];
  const netOp = ramp(u, 2.3, 0.3);
  const nodes = NN.map((n, l) => Array.from({ length: n }, (_, j) => [300 + (l * 480) / (NL - 1), netY - 30 + (60 * (j + 0.5)) / n]));
  const counts: Record<string, number> = {}; FEEDS.forEach((f) => f.boxes.forEach((b) => { const k = String(b[4]); counts[k] = (counts[k] || 0) + 1; }));
  const tops = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => [gx(X0 + (i % 4) * (TW + G) + TW / 2), gy(Y0 + Math.floor(i / 4) * (TH + G) + TH)]);
  return (
    <AbsoluteFill style={{ opacity: out }}>
      {/* step title */}
      <div style={{ position: "absolute", top: 312, width: W, textAlign: "center" }}>
        <span key={step} style={{ display: "inline-block", fontFamily: "Inter", fontWeight: 700, fontSize: 25, letterSpacing: 2, color: "#eef3f8", padding: "8px 18px", borderRadius: 10, background: "rgba(6,12,18,0.8)", border: "1.5px solid rgba(80,220,255,0.55)", opacity: ramp(u, [0.2, 1.2, 2.3][step], 0.25) }}>
          <span style={{ color: CY }}>{titles[step].slice(0, 1)}</span>{titles[step].slice(1)}
        </span>
      </div>
      {/* feeds grid */}
      <AbsoluteFill style={{ transform: `scale(${gs})`, transformOrigin: `540px ${Y0}px` }}>
      <div style={{ position: "absolute", left: X0 - 14, top: Y0 - 14, width: 4 * TW + 3 * G + 28, height: 2 * TH + G + 28, borderRadius: 18, background: "linear-gradient(180deg, rgba(10,22,34,0.72), rgba(4,10,16,0.82))", border: "1px solid rgba(80,220,255,0.35)", boxShadow: "0 0 40px rgba(40,150,255,0.25), inset 0 1px 0 rgba(255,255,255,0.08)", backdropFilter: "blur(6px)", opacity: ramp(u, 0.15, 0.3) * dimT }} />
      {FEEDS.map((f, i) => {
        const x = X0 + (i % 4) * (TW + G), y = Y0 + Math.floor(i / 4) * (TH + G);
        const pop = ramp(u, 0.25 + i * 0.06, 0.25);
        return (
          <div key={i} style={{ position: "absolute", left: x, top: y + 10 * (1 - pop), width: TW, height: TH, borderRadius: 8, overflow: "hidden", opacity: pop * dimT, border: "1.5px solid rgba(80,220,255,0.45)", boxShadow: "0 6px 18px rgba(0,0,0,0.5)", background: "#000" }}>
            <Img src={staticFile(`feed_${i}.jpg`)} style={{ width: TW, height: TH, transform: `scale(${1.04 + 0.03 * Math.sin(u * 1.3 + i)})` }} />
            <AbsoluteFill style={{ background: "repeating-linear-gradient(0deg, rgba(0,0,0,0.18) 0px, rgba(0,0,0,0.18) 1px, transparent 1px, transparent 3px), radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.55) 100%)" }} />
            <svg width={TW} height={TH} style={{ position: "absolute", left: 0, top: 0 }}>
              {f.boxes.map((b, k) => {
                const [bx0, by0, bx1, by1] = (b as number[]).map((v, j) => v * (j % 2 ? TH : TW)); const lab = String(b[4]);
                const o = ramp(u, 1.2 + 0.7 * ((x + (bx0 + bx1) / 2 - X0) / (4 * TW + 3 * G)), 0.15);
                if (o <= 0) return null;
                return (
                  <g key={k} opacity={o}>
                    <rect x={bx0} y={by0} width={bx1 - bx0} height={by1 - by0} fill={BOXC[lab]} fillOpacity={0.12} stroke={BOXC[lab]} strokeOpacity={0.55} strokeWidth={1} />
                    {(() => { const L = Math.min(9, (bx1 - bx0) / 3, (by1 - by0) / 3); return <path d={`M ${bx0} ${by0 + L} V ${by0} H ${bx0 + L} M ${bx1 - L} ${by0} H ${bx1} V ${by0 + L} M ${bx1} ${by1 - L} V ${by1} H ${bx1 - L} M ${bx0 + L} ${by1} H ${bx0} V ${by1 - L}`} fill="none" stroke={BOXC[lab]} strokeWidth={2.2} />; })()}
                    <rect x={bx0} y={Math.max(0, by0 - 11)} width={lab.length * 6.2 + 6} height={11} rx={2} fill={BOXC[lab]} />
                    <text x={bx0 + 3} y={Math.max(0, by0 - 11) + 8.8} fontFamily="Inter" fontWeight={700} fontSize={8.5} fill="#05080c">{lab}</text>
                  </g>
                );
              })}
              <text x={7} y={TH - 7} fontFamily="Inter" fontWeight={700} fontSize={10.5} letterSpacing={1} fill="white" style={{ textShadow: "0 1px 3px #000" } as React.CSSProperties}>{f.label}</text>
              <circle cx={TW - 11} cy={11} r={3.5} fill="#ff4d4d" opacity={0.6 + 0.4 * Math.sin(u * 8)} />
            </svg>
          </div>
        );
      })}
      </AbsoluteFill>
      {/* scan sweep */}
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <defs>
          <linearGradient id="scanG" x1="0" x2="1"><stop offset="0" stopColor={CY} stopOpacity={0} /><stop offset="1" stopColor={CY} stopOpacity={0.5} /></linearGradient>
        </defs>
        {scanOp > 0 && <rect x={scanX - 60} y={Y0 - 6} width={60} height={2 * TH + G + 12} fill="url(#scanG)" opacity={scanOp} />}
        {scanOp > 0 && <line x1={scanX} x2={scanX} y1={Y0 - 6} y2={Y0 + 2 * TH + G + 6} stroke={CY} strokeWidth={2.5} opacity={scanOp} />}
        {/* data flowing into the network, then into the screen */}
        {netOp > 0 && (
          <g opacity={netOp}>
            <rect x={262} y={netY - 42} width={556} height={84} rx={14} fill="rgba(6,12,18,0.72)" stroke="rgba(80,220,255,0.45)" strokeWidth={1.5} />
            {tops.map((p, i) => <path key={"f" + i} d={`M ${p[0]} ${p[1] + 2} C ${p[0]} ${netY - 40}, ${nodes[0][Math.min(5, Math.round(i * 0.72))][0] - 40} ${nodes[0][Math.min(5, Math.round(i * 0.72))][1]}, ${nodes[0][Math.min(5, Math.round(i * 0.72))][0]} ${nodes[0][Math.min(5, Math.round(i * 0.72))][1]}`} fill="none" stroke={CY} strokeOpacity={0.35} strokeWidth={1.5} strokeDasharray="4 6" strokeDashoffset={-u * 60} />)}
            {tops.map((p, i) => { const n = nodes[0][Math.min(5, Math.round(i * 0.72))]; return [0, 0.33, 0.66].map((ph) => { const q = (u * 1.6 + ph + i * 0.13) % 1; const mt = 1 - q; const cy1 = netY - 40;
              const x = mt * mt * mt * p[0] + 3 * mt * mt * q * p[0] + 3 * mt * q * q * (n[0] - 40) + q * q * q * n[0];
              const y = mt * mt * mt * p[1] + 3 * mt * mt * q * cy1 + 3 * mt * q * q * n[1] + q * q * q * n[1];
              return <circle key={`pt${i}_${ph}`} cx={x} cy={y} r={3} fill="#bff4ff" opacity={0.9} style={{ filter: "drop-shadow(0 0 4px #50dcff)" }} />; }); })}
            {nodes.slice(0, -1).map((col, l) => col.map((a, i) => nodes[l + 1].map((b, j) => ((i + j + l) % 2 === 0 ? <line key={`${l}_${i}_${j}`} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={CY} strokeOpacity={0.12 + 0.25 * Math.max(0, Math.sin(u * 7 - l * 1.3 + i * 0.4))} strokeWidth={1} /> : null))))}
            {nodes.map((col, l) => col.map((a, i) => <circle key={`n${l}_${i}`} cx={a[0]} cy={a[1]} r={4} fill={l === NL - 1 ? "#ffffff" : CY} opacity={0.5 + 0.5 * Math.max(0, Math.sin(u * 7 - l * 1.3 + i * 0.4))} />))}
            <text x={540} y={netY - 50} textAnchor="middle" fontFamily="Inter" fontWeight={700} fontSize={17} letterSpacing={2.5} fill={CY}>NEURAL NETWORK</text>
            {(() => { const a = nodes[NL - 1][1], prog = ramp(u, 2.7, 0.4); const yEnd = a[1] + (scr.y0 - 6 - a[1]) * prog; return (
              <g>
                <path d={`M ${a[0]} ${a[1]} C ${a[0] + 70} ${a[1]}, ${(scr.x0 + scr.x1) / 2 + 40} ${a[1] + 10}, ${(scr.x0 + scr.x1) / 2} ${Math.max(a[1], yEnd)}`} fill="none" stroke={CY} strokeWidth={10} opacity={prog > 0 ? 0.25 : 0} style={{ filter: "blur(5px)" }} />
                <path d={`M ${a[0]} ${a[1]} C ${a[0] + 70} ${a[1]}, ${(scr.x0 + scr.x1) / 2 + 40} ${a[1] + 10}, ${(scr.x0 + scr.x1) / 2} ${Math.max(a[1], yEnd)}`} fill="none" stroke="#bff4ff" strokeWidth={3} opacity={prog > 0 ? 0.95 : 0} strokeDasharray="10 8" strokeDashoffset={-u * 90} />
              </g>
            ); })()}
          </g>
        )}
        {/* the screen lights up as the 3D view */}
        {(() => { const g = ramp(u, 3.0, 0.3); if (g <= 0) return null; return (
          <g opacity={g}>
            <rect x={scr.x0 - 4} y={scr.y0 - 4} width={scr.x1 - scr.x0 + 8} height={scr.y1 - scr.y0 + 8} rx={14} fill="none" stroke={CY} strokeWidth={3} />
            <rect x={scr.x0 - 10} y={scr.y0 - 10} width={scr.x1 - scr.x0 + 20} height={scr.y1 - scr.y0 + 20} rx={18} fill="none" stroke={CY} strokeOpacity={0.3} strokeWidth={6} style={{ filter: "blur(4px)" }} />
            {(() => { const k = ease((u - 3.0) / 0.55); if (k <= 0 || k >= 1) return null; const yy = scr.y0 + (scr.y1 - scr.y0) * k; return <rect x={scr.x0} y={yy - 26} width={scr.x1 - scr.x0} height={26} fill={CY} opacity={0.28 * Math.sin(Math.PI * k)} style={{ filter: "blur(6px)" }} />; })()}
            <text x={(scr.x0 + scr.x1) / 2} y={scr.y1 + 34} textAnchor="middle" fontFamily="Inter" fontWeight={700} fontSize={22} letterSpacing={3} fill={CY} opacity={ramp(u, 3.15, 0.3)}>3D VECTOR SPACE · LIVE</text>
          </g>
        ); })()}
      </svg>
      {/* object counter */}
      <div style={{ position: "absolute", top: Y0 + 2 * TH + G + 14, width: W, textAlign: "center", opacity: ramp(u, 1.5, 0.3) * (1 - ramp(u, 2.3, 0.2)) }}>
        {Object.entries(counts).map(([k, v]) => (
          <span key={k} style={{ display: "inline-block", margin: "0 7px", fontFamily: "Inter", fontWeight: 700, fontSize: 20, letterSpacing: 1.5, color: BOXC[k], padding: "5px 12px", borderRadius: 8, background: "rgba(6,12,18,0.78)" }}>{v} {k === "PERSON" ? (v > 1 ? "PEOPLE" : "PERSON") : k + (v > 1 ? "S" : "")}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

// ---------- full-screen AI explainer after the cameras, then it shrinks into the car's screen
const Explainer: React.FC<{ u: number }> = ({ u }) => {
  const T_SHRINK = 2.65, T_END = 3.35;
  if (u >= T_END) return null;
  const k = ease((u - T_SHRINK) / (T_END - T_SHRINK)); // shrink progress
  const step = u < 0.85 ? 0 : u < 1.75 ? 1 : 2;
  const titles = [["1", "8 CAMERAS SEE ALL AROUND"], ["2", "NEURAL NET FINDS EVERY OBJECT"], ["3", "FUSED INTO ONE 3D VIEW"]];
  const subs = ["36 frames a second from every camera", "cars · people · lanes · traffic lights", "distance, speed and the path ahead"];
  const TW = 300, TH = 169, G = 13, X0 = (W - 2 * TW - G) / 2, Y0 = 455;
  const fuse = ease((u - 1.75) / 0.55); // feeds collapse into the 3D view
  const scanY = Y0 - 10 + (4 * TH + 3 * G + 20) * ease((u - 0.85) / 0.7), scanOp = ramp(u, 0.85, 0.1) * (1 - ramp(u, 1.55, 0.15));
  // panel = fused 3D view, centre of frame, then flies into the dashboard screen of the in-car clip
  const PW = 760, PH = 466, PX = (W - PW) / 2, PY = 560;
  const sz = clipZoom(T_END * 30), sx = (x: number) => 550.4 + (x - 550.4) * sz, sy = (y: number) => 930.4 + (y - 930.4) * sz;
  const tgt = { x: sx(331), y: sy(820), w: sx(757) - sx(331), h: sy(1081) - sy(820) };
  const px = PX + (tgt.x - PX) * k, py = PY + (tgt.y - PY) * k, pw = PW + (tgt.w - PW) * k, ph = PH + (tgt.h - PH) * k;
  const panelOp = ramp(u, 1.85, 0.35) * (1 - ramp(u, T_END - 0.35, 0.3));
  const bgOp = 1 - ramp(u, T_SHRINK + 0.05, 0.5);
  const counts: Record<string, number> = {}; FEEDS.forEach((f) => f.boxes.forEach((b) => { const kk = String(b[4]); counts[kk] = (counts[kk] || 0) + 1; }));
  const tOp = 1 - ramp(u, T_SHRINK - 0.1, 0.25);
  return (
    <AbsoluteFill>
      {/* dark lab background with a faint grid */}
      <AbsoluteFill style={{ opacity: bgOp, background: "radial-gradient(ellipse 70% 45% at 50% 42%, #0d2238 0%, #060b12 60%, #03060a 100%)" }}>
        <AbsoluteFill style={{ backgroundImage: "linear-gradient(rgba(80,220,255,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(80,220,255,0.06) 1px, transparent 1px)", backgroundSize: "54px 54px", backgroundPosition: `0 ${u * 30}px` }} />
      </AbsoluteFill>
      {/* step title */}
      <div style={{ position: "absolute", top: 300, width: W, textAlign: "center", opacity: tOp }}>
        <div key={step} style={{ opacity: ramp(u, [0.05, 0.85, 1.75][step], 0.2), transform: `translateY(${10 * (1 - ramp(u, [0.05, 0.85, 1.75][step], 0.25))}px)` }}>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 14, fontFamily: "Inter", fontWeight: 700, fontSize: 40, letterSpacing: 1.5, color: "white" }}>
            <span style={{ width: 54, height: 54, borderRadius: 27, background: CY, color: "#04121a", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 30 }}>{titles[step][0]}</span>{titles[step][1]}
          </div>
          <div style={{ marginTop: 10, fontFamily: "Inter", fontWeight: 600, fontSize: 24, letterSpacing: 1.5, color: "rgba(190,215,230,0.85)" }}>{subs[step]}</div>
        </div>
      </div>
      {/* camera feeds: 2 x 4, then they fly into the 3D view */}
      {FEEDS.map((f, i) => {
        const cx0 = X0 + (i % 2) * (TW + G), cy0 = Y0 + Math.floor(i / 2) * (TH + G);
        const pop = ramp(u, 0.08 + i * 0.07, 0.3);
        const tx = (W / 2 - (cx0 + TW / 2)) * fuse, ty = (PY + PH / 2 - (cy0 + TH / 2)) * fuse, sc = 1 - 0.75 * fuse;
        const op = pop * (1 - ramp(u, 1.95, 0.25));
        if (op <= 0.001) return null;
        return (
          <div key={i} style={{ position: "absolute", left: cx0, top: cy0, width: TW, height: TH, borderRadius: 12, overflow: "hidden", opacity: op, transform: `translate(${tx}px, ${ty + 14 * (1 - pop)}px) scale(${sc * (0.94 + 0.06 * pop)})`, border: "1.5px solid rgba(80,220,255,0.5)", boxShadow: "0 10px 30px rgba(0,0,0,0.6), 0 0 18px rgba(40,150,255,0.18)", background: "#000" }}>
            <Img src={staticFile(`feed_${i}.jpg`)} style={{ width: TW, height: TH, transform: `scale(${1.05 + 0.03 * Math.sin(u * 1.4 + i)})` }} />
            <AbsoluteFill style={{ background: "repeating-linear-gradient(0deg, rgba(0,0,0,0.16) 0px, rgba(0,0,0,0.16) 1px, transparent 1px, transparent 3px), radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.5) 100%)" }} />
            <svg width={TW} height={TH} style={{ position: "absolute", left: 0, top: 0 }}>
              {f.boxes.map((b, kk) => {
                const [bx0, by0, bx1, by1] = (b as number[]).map((v, j) => v * (j % 2 ? TH : TW)); const lab = String(b[4]);
                const o = ramp(u, 0.85 + 0.7 * ((cy0 + (by0 + by1) / 2 - Y0) / (4 * TH + 3 * G)), 0.15);
                if (o <= 0) return null;
                const L = Math.min(12, (bx1 - bx0) / 3, (by1 - by0) / 3);
                return (
                  <g key={kk} opacity={o}>
                    <rect x={bx0} y={by0} width={bx1 - bx0} height={by1 - by0} fill={BOXC[lab]} fillOpacity={0.12} stroke={BOXC[lab]} strokeOpacity={0.5} strokeWidth={1} />
                    <path d={`M ${bx0} ${by0 + L} V ${by0} H ${bx0 + L} M ${bx1 - L} ${by0} H ${bx1} V ${by0 + L} M ${bx1} ${by1 - L} V ${by1} H ${bx1 - L} M ${bx0 + L} ${by1} H ${bx0} V ${by1 - L}`} fill="none" stroke={BOXC[lab]} strokeWidth={2.6} />
                    <rect x={bx0} y={Math.max(0, by0 - 16)} width={lab.length * 8.6 + 10} height={16} rx={3} fill={BOXC[lab]} />
                    <text x={bx0 + 5} y={Math.max(0, by0 - 16) + 12.5} fontFamily="Inter" fontWeight={700} fontSize={12} fill="#05080c">{lab}</text>
                  </g>
                );
              })}
              <text x={10} y={TH - 10} fontFamily="Inter" fontWeight={700} fontSize={15} letterSpacing={1.2} fill="white" style={{ textShadow: "0 1px 4px #000" } as React.CSSProperties}>{f.label}</text>
              <circle cx={TW - 14} cy={14} r={4.5} fill="#ff4d4d" opacity={0.6 + 0.4 * Math.sin(u * 8)} />
            </svg>
          </div>
        );
      })}
      {/* scan bar */}
      {scanOp > 0 && (
        <svg width={W} height={H} style={{ position: "absolute" }}>
          <defs><linearGradient id="exScan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={CY} stopOpacity={0} /><stop offset="1" stopColor={CY} stopOpacity={0.45} /></linearGradient></defs>
          <rect x={X0 - 12} y={scanY - 70} width={2 * TW + G + 24} height={70} fill="url(#exScan)" opacity={scanOp} />
          <line x1={X0 - 12} x2={X0 + 2 * TW + G + 12} y1={scanY} y2={scanY} stroke={CY} strokeWidth={3} opacity={scanOp} />
        </svg>
      )}
      {/* object tally */}
      <div style={{ position: "absolute", top: Y0 + 4 * TH + 3 * G + 22, width: W, textAlign: "center", opacity: ramp(u, 1.2, 0.25) * (1 - ramp(u, 1.85, 0.2)) }}>
        {Object.entries(counts).map(([kk, v]) => (
          <span key={kk} style={{ display: "inline-block", margin: "0 8px", fontFamily: "Inter", fontWeight: 700, fontSize: 26, letterSpacing: 1.5, color: BOXC[kk], padding: "7px 16px", borderRadius: 10, background: "rgba(6,12,18,0.85)", border: `1px solid ${BOXC[kk]}55` }}>{v} {kk === "PERSON" ? (v > 1 ? "PEOPLE" : "PERSON") : kk + (v > 1 ? "S" : "")}</span>
        ))}
      </div>
      {/* fused 3D view (vector space), then into the car screen */}
      {panelOp > 0.001 && (
        <div style={{ position: "absolute", left: px, top: py, width: pw, height: ph, borderRadius: 18 - 10 * k, overflow: "hidden", opacity: panelOp, border: `2px solid rgba(80,220,255,${0.7 * (1 - k) + 0.2})`, boxShadow: `0 0 ${50 * (1 - k) + 10}px rgba(40,150,255,0.35)` }}>
          <Sequence from={Math.round(S.s3b * 30)} durationInFrames={141} layout="none"><OffthreadVideo src={staticFile("screen_fsd2.mp4")} muted style={{ position: "absolute", width: pw, height: ph }} /></Sequence>
        </div>
      )}
      {/* labels on the fused view */}
      {(() => { const o = ramp(u, 2.05, 0.25) * (1 - ramp(u, T_SHRINK - 0.1, 0.2)); if (o <= 0) return null; return (
        <div style={{ position: "absolute", top: PY + PH + 22, width: W, textAlign: "center", opacity: o }}>
          {[["YOUR CAR", "#e0302a"], ["OTHER CARS", "#a7aeb8"], ["PLANNED PATH", "#3b78ff"]].map(([l, c]) => (
            <span key={l} style={{ display: "inline-flex", alignItems: "center", gap: 8, margin: "0 12px", fontFamily: "Inter", fontWeight: 700, fontSize: 22, letterSpacing: 1.5, color: "#e8eef5" }}>
              <span style={{ width: 14, height: 14, borderRadius: 4, background: c }} />{l}
            </span>
          ))}
        </div>
      ); })()}
    </AbsoluteFill>
  );
};

// ---------- neural network explainer: pixels -> edges -> shapes -> objects, then 8 views -> one 3D map -> car screen
const NN = nnJson as { boxes: (number | string)[][]; patch: { cx: number; cy: number; v: number[][] } };
const NN_BOX = NN.boxes.filter((b) => (b[5] as number) >= 50);
const PARTS: { t: string; c?: [number, number, number]; r?: [number, number, number, number] }[] = [
  { t: "HEAD", c: [221, 232, 24] }, { t: "LEGS", r: [182, 400, 262, 536] }, { t: "WHEEL", c: [790, 500, 24] },
  { t: "TAIL LIGHT", c: [852, 386, 18] }, { t: "TAIL LIGHT", c: [44, 372, 16] }, { t: "LAMP", c: [665, 82, 18] },
];
const nnCol = (lab: string) => (lab === "PERSON" ? "#ffc94d" : lab === "TRAFFIC LIGHT" ? "#7dff9a" : CY);
// one frame, drawn in its own 960x540 space, in any of the four "what the network sees" modes
const NNFrame: React.FC<{ w: number; px: number; ed: number; sh: number; ob: number; obT?: number; small?: boolean; noLabel?: boolean }> = ({ w, px, ed, sh, ob, obT = 99, small, noLabel }) => {
  const k = w / 960, h = 540 * k;
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: w, height: h }}>
      <Img src={staticFile("nn_frame.jpg")} style={{ position: "absolute", width: w, height: h, filter: `brightness(${1 - 0.45 * sh})` }} />
      {px > 0 && <Img src={staticFile("nn_pixels.png")} style={{ position: "absolute", width: w, height: h, imageRendering: "pixelated", opacity: px }} />}
      {ed > 0 && <Img src={staticFile("nn_edges.jpg")} style={{ position: "absolute", width: w, height: h, opacity: ed }} />}
      <svg width={w} height={h} viewBox="0 0 960 540" style={{ position: "absolute", left: 0, top: 0 }}>
        {sh > 0 && <g opacity={sh}>
          <image href={staticFile("nn_edges.jpg")} width={960} height={540} opacity={0.35} style={{ mixBlendMode: "screen" }} />
          {PARTS.map((p, i) => {
            const o = small ? 1 : ramp(sh * 3 - i * 0.3, 0, 0.6);
            const lx = p.c ? p.c[0] + p.c[2] + 8 : p.r![2] + 8, ly = p.c ? p.c[1] - p.c[2] : p.r![1];
            const right = lx > 860;
            return (
              <g key={i} opacity={o}>
                {p.c ? <circle cx={p.c[0]} cy={p.c[1]} r={p.c[2]} fill="rgba(255,120,220,0.18)" stroke="#ff7ad9" strokeWidth={4} /> : <rect x={p.r![0]} y={p.r![1]} width={p.r![2] - p.r![0]} height={p.r![3] - p.r![1]} rx={14} fill="rgba(255,120,220,0.16)" stroke="#ff7ad9" strokeWidth={4} />}
                {!small && <g transform={`translate(${right ? (p.c ? p.c[0] - p.c[2] - 8 : p.r![0] - 8) : lx} ${ly})`}>
                  <rect x={right ? -p.t.length * 14 - 16 : 0} y={-26} width={p.t.length * 14 + 16} height={30} rx={6} fill="#ff7ad9" />
                  <text x={right ? -8 : 8} y={-5} textAnchor={right ? "end" : "start"} fontFamily="Inter" fontWeight={700} fontSize={20} fill="#1a0614">{p.t}</text>
                </g>}
              </g>
            );
          })}
        </g>}
        {ob > 0 && <g opacity={ob}>
          {NN_BOX.map((b, i) => {
            const [x0, y0, x1, y1] = b as number[]; const lab = String(b[4]), conf = b[5] as number, col = nnCol(lab);
            const at = lab === "CAR" ? 0 : lab === "PERSON" ? 0.45 : 0.95; const o = small ? 1 : ramp(obT, at, 0.2);
            if (o <= 0) return null;
            const L = Math.min(22, (x1 - x0) / 3, (y1 - y0) / 3), txt = `${lab} ${conf}%`;
            return (
              <g key={i} opacity={o}>
                <rect x={x0} y={y0} width={x1 - x0} height={y1 - y0} fill={col} fillOpacity={0.12} stroke={col} strokeOpacity={0.6} strokeWidth={2} />
                <path d={`M ${x0} ${y0 + L} V ${y0} H ${x0 + L} M ${x1 - L} ${y0} H ${x1} V ${y0 + L} M ${x1} ${y1 - L} V ${y1} H ${x1 - L} M ${x0 + L} ${y1} H ${x0} V ${y1 - L}`} fill="none" stroke={col} strokeWidth={5} />
                {!small && !noLabel && <g>
                  <rect x={Math.min(x0, 960 - txt.length * 15 - 14)} y={Math.max(0, y0 - 34)} width={txt.length * 15 + 14} height={32} rx={6} fill={col} />
                  <text x={Math.min(x0, 960 - txt.length * 15 - 14) + 8} y={Math.max(0, y0 - 34) + 23} fontFamily="Inter" fontWeight={700} fontSize={21} fill="#05080c">{txt}</text>
                </g>}
              </g>
            );
          })}
        </g>}
      </svg>
    </div>
  );
};
const DOTS = dotsJson as { w: number; h: number; c: string[] };
const ORG = orgJson as unknown as { rings: { x: number; y: number; r: number; role: string; L: number[][] }[]; strands: [string, number, number, number][]; tips: number[][]; tags: { x: number; y: number; t: string; k: number; d: number }[] };
const outCell = (j: number) => ORG.rings.find((r) => r.role === OUTS[j][0])!;
// infinite zoom: a full copy of the network sits inside the centre cell; camera scales about the fixed point
const DIVE = (() => {
  const C = [560, 910], ct = [ORG.rings[0].x, ORG.rings[0].y], m = (ORG.rings[0].r * 0.92) / 580;
  const px = (ct[0] - m * C[0]) / (1 - m), py = (ct[1] - m * C[1]) / (1 - m);
  const z = (u: number) => {
    if (u < 4.9) return 0;
    if (u < 7.4) { const x = (u - 4.9) / 2.5; return 2 * (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2); }
    if (u < 8.0) return 2 - 2 * ease((u - 7.4) / 0.6);
    return -0.32 * ease((u - 8.0) / 0.8);
  };
  return { m, px, py, z };
})();
const rnd = (i: number) => { const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x); };
const NET_Y = [920, 1010, 1100, 1185];
const NET_N = [12, 9, 7, 3];
const netX = (L: number, j: number) => (L === 3 ? [300, 540, 780][j] : 150 + (j * 780) / (NET_N[L] - 1));
// C: colour-coded firing - each region glows in the colour of what it is finding
const ZC = [[255, 201, 77], [80, 220, 255], [125, 255, 154]];
const hex2 = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const zoneRGB = (x: number) => { const t = Math.max(0, Math.min(2, (x - 300) / 260)); const i = Math.min(1, Math.floor(t)), f = t - i; return ZC[i].map((v, c) => v + (ZC[i + 1][c] - v) * f); };
const mixC = (base: string, x: number, t: number) => { if (t <= 0.001) return base; const a = hex2(base), b = zoneRGB(x); return `rgb(${a.map((v, c) => Math.round(v + (b[c] - v) * t)).join(",")})`; };
const STRAND_X = ORG.strands.map(([d]) => { const m = /M\s*(-?[\d.]+)/.exec(d); return m ? Number(m[1]) : 560; });
const OUTS: [string, string, string, number][] = [["CAR", "chip_car", CY, 9.0], ["PERSON", "chip_person", "#ffc94d", 9.45], ["TRAFFIC LIGHT", "chip_light", "#7dff9a", 9.95]];
const CHIP_PX: Record<string, [number, number]> = { chip_car: [886, 292], chip_person: [880, 292], chip_light: [970, 292] };
const backOut = (x: number) => { const t = Math.max(0, Math.min(1, x)), c = 1.25; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); };

const FEED_DOTS = feedDotsJson as string[][];
const RJ = recogJson as Record<string, number[][]>;
const REC = [
  { key: "car", pts: RJ.car, x: 565, y: 1050, s: 0.78, col: "#50dcff" },
  { key: "person", pts: RJ.person, x: 265, y: 1035, s: 0.7, col: "#ffc94d" },
  { key: "light", pts: RJ.light, x: 845, y: 1020, s: 0.64, col: "#7dff9a" },
];
const cellXY = (j: number, u: number) => { const oc = outCell(j), zs = Math.pow(DIVE.m, -DIVE.z(u)), oy = 60 * ease((u - 8.0) / 0.8); return [DIVE.px + zs * (oc.x - DIVE.px), DIVE.py + zs * (oc.y - DIVE.py) + oy]; };
// the new car-screen view, pinned onto the dashboard screen of the in-car clip once the explainer hands over
const CarScreenOverlay: React.FC<{ t: number }> = ({ t }) => {
  const sz = clipZoom((t - S.car) * 30 / CAR_K + CAR_F0), sxx = (x: number) => 550.4 + (x - 550.4) * sz, syy = (y: number) => 930.4 + (y - 930.4) * sz;
  const x = sxx(331), y = syy(820), w = sxx(757) - x, h = syy(1081) - y;
  return (
    <>
      {/* dark bezel: covers the clip's own (light) screen edges so nothing peeks out as the camera moves */}
      <div style={{ position: "absolute", left: x - 7 * sz, top: y - 7 * sz, width: w + 14 * sz, height: h + 14 * sz, borderRadius: 11 * sz, background: "#07090c", boxShadow: "0 0 0 1px rgba(60,70,85,0.35)" }} />
      <div style={{ position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 6 * sz, overflow: "hidden" }}>
        <Sequence from={Math.round(S.car * 30) - CAR_F0} durationInFrames={170} layout="none"><OffthreadVideo src={staticFile("screen_fsd2.mp4")} muted style={{ position: "absolute", left: -2, top: -2, width: w + 4, height: h + 4 }} /></Sequence>
        <div style={{ position: "absolute", inset: 0, borderRadius: 6 * sz, boxShadow: "inset 0 0 0 2px #07090c, inset 0 0 10px rgba(0,0,0,0.6)" }} />
      </div>
    </>
  );
};
// pull-out: the car shot starts zoomed so its dashboard screen sits exactly where the 3D-map panel is, then the camera backs out into the cabin
const PULL = (() => {
  const t0 = S.s3b + 11.8 - NN_D, a = S.s3b + 12.3 - NN_D, d = 1.15;
  const sz = clipZoom((t0 - S.car) * 30 / CAR_K + CAR_F0), sxx = (x: number) => 550.4 + (x - 550.4) * sz, syy = (y: number) => 930.4 + (y - 930.4) * sz;
  const tx = sxx(331), ty = syy(820), tw = sxx(757) - tx, th = syy(1081) - ty;
  const PW = 760, PH = 466, PX = (W - PW) / 2, PY = 520;
  const k0 = PW / tw;
  const Fx = (PX + PW / 2 - k0 * (tx + tw / 2)) / (1 - k0), Fy = (PY + PH / 2 - k0 * (ty + th / 2)) / (1 - k0);
  const k = (t: number) => (t < S.car || t > a + d + 0.05 ? 1 : k0 + (1 - k0) * ease((t - a) / d));
  return { style: (t: number): React.CSSProperties => { const kk = k(t); return kk === 1 ? {} : { transform: `scale(${kk})`, transformOrigin: `${Fx}px ${Fy}px` }; } };
})();
const NNExplainer: React.FC<{ u: number }> = ({ u: ur }) => {
  const u = nnWarp(ur);
  const T = { lock: -0.8, brk: 1.0, pour: 3.3, fire: 5.0, back: 7.95, fuse: 11.1, shrink: 11.8, end: 12.55 };
  if (u >= T.end || u < T.lock) return null;
  const FW = 900, FH = 506, FX = 90, FY = 340;
  const cw = FW / DOTS.w, ch = FH / DOTS.h;
  // 1) lock-on: the detection frame's street band glides into the panel
  const g = backOut((u - 0.1) / 0.8);
  const r0 = u < 0.9 ? { x: 90 * g, y: 420 - 80 * g, w: 1080 - 180 * g } : { x: FX, y: FY, w: FW };
  const lockOp = ramp(u, T.lock, 0.15);
  const bgIn = ramp(u, -0.4, 0.33);
  const SC0 = -0.74, scP = ease((u - SC0) / 0.7), scanning = u < SC0 + 0.72; // scanner sweep progress
  const b = ease((u - T.brk) / 1.4);
  const back = ease((u - T.back) / 0.9);
  const imgOp = (1 - ramp(u, T.brk, 0.8)) + ramp(u, T.back, 0.9);
  const netOp = ramp(u, 2.3, 0.4) * (1 - ramp(u, T.fuse - 0.35, 0.35));
  // punch zoom on each answer landing + on the fast flash
  const punch = (at: number, a: number) => a * Math.sin(Math.PI * Math.max(0, Math.min(1, (u - at) / 0.28)));
  const pz = 1 + punch(9.7, 0.035) + punch(10.15, 0.035) + punch(10.65, 0.035);
  // fuse + shrink into the car screen
  const fz = ease((u - T.fuse) / 0.55), kk = 0;
  const sz = clipZoom((T.end + S.s3b - S.car - NN_D) * 30 / CAR_K + CAR_F0), sxx = (x: number) => 550.4 + (x - 550.4) * sz, syy = (y: number) => 930.4 + (y - 930.4) * sz;
  const tgt = { x: sxx(331), y: syy(820), w: sxx(757) - sxx(331), h: syy(1081) - syy(820) };
  const PW = 760, PH = 466, PX = (W - PW) / 2, PY = 520;
  const fx = r0.x + (PX - r0.x) * fz, fy = r0.y + (PY - r0.y) * fz, fw = r0.w + (PW - r0.w) * fz;
  const fh0 = fw * (fz > 0 ? PH / PW + (FH / FW - PH / PW) * (1 - fz) : FH / FW);
  let bx = fx + (tgt.x - fx) * kk, by = fy + (tgt.y - fy) * kk, bw = fw + (tgt.w - fw) * kk, bh = fh0 + (tgt.h - fh0) * kk;
  if (pz !== 1) { bx -= (bw * (pz - 1)) / 2; by -= (bh * (pz - 1)) / 2; bw *= pz; bh *= pz; }
  const bgOp = bgIn * (1 - ramp(u, T.shrink + 0.1, 0.55));
  const obT = u - 9.7;
  const arrived = ramp(u, T.pour + 0.6, 1.4);
  const fireLayer = (L: number) => ramp(u, T.fire + L * 0.55, 0.25);
  // network 3D reveal: rises from flat, then sways gently; punches on the fast flash
  const tilt = 62 * (1 - ease((u - 2.6) / 0.9)) + 10 + 3 * Math.sin(u * 1.3);
  const flashAt = T.fire + 1.45, sweep = (u - flashAt) / 0.45;
  const npz = 1 + punch(flashAt, 0.045);
  const edges: { L: number; a: number; c: number; id: number }[] = [];
  for (let L = 0; L < 3; L++) for (let a = 0; a < NET_N[L]; a++) for (let c = 0; c < NET_N[L + 1]; c++) edges.push({ L, a, c, id: L * 1000 + a * 31 + c });
  const frameEdge = Math.max(1 - b, back, fz);
  // shockwave from the pedestrian when the frame shatters
  const shock = (u - T.brk) / 0.7;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ opacity: bgOp, background: "radial-gradient(ellipse 70% 45% at 50% 42%, #0d2238 0%, #060b12 60%, #03060a 100%)" }}>
        <AbsoluteFill style={{ backgroundImage: "linear-gradient(rgba(80,220,255,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(80,220,255,0.06) 1px, transparent 1px)", backgroundSize: "54px 54px", backgroundPosition: `0 ${u * 30}px` }} />
      </AbsoluteFill>
      {/* the network: organic fibre cells, with an infinite zoom dive into the centre cell */}
      {netOp > 0 && (() => {
        const grow = ease((u - 2.4) / 1.1);
        const breathe = 1 + 0.012 * Math.sin(u * 1.1);
        const z = DIVE.z(u);
        const outY = 170 * ease((u - 8.0) / 0.8);
        const dimAll = Math.min(1 - 0.5 * ramp(u, 8.1, 0.7), 1 - 0.8 * ramp(u, 6.45, 0.3) * (1 - ramp(u, 9.5, 0.5)));
        const kMin = Math.floor(z) - 1, levels: number[] = [];
        for (let k = Math.max(0, kMin); k <= Math.floor(z) + 2; k++) levels.push(k);
        const lvlScale = (k: number) => Math.pow(DIVE.m, k - z) * breathe;
        const toScreen = (k: number, x: number, y: number) => { const s = lvlScale(k); return [DIVE.px + s * (x - DIVE.px), DIVE.py + s * (y - DIVE.py) + outY]; };
        const cellFlash = (k: number, i: number) => {
          const R = ORG.rings[i]; const d = Math.hypot(R.x - 600, R.y - 985) / 700, t0 = T.fire + k * 0.85;
          const w1 = Math.max(0, Math.sin(Math.PI * Math.min(1, Math.max(0, (u - t0 - d * 0.6) / 0.45))));
          const w2 = Math.max(0, Math.sin(Math.PI * Math.min(1, Math.max(0, (u - flashAt - d * 0.4) / 0.3))));
          return Math.max(w1, w2);
        };
        const domK = Math.max(0, Math.round(z));
        const tint = ramp(u, T.fire - 0.1, 0.6) * (1 - 0.4 * ramp(u, T.back + 0.3, 0.5));
        return (
          <div style={{ position: "absolute", inset: 0, opacity: netOp * dimAll }}>
            <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
              {levels.map((k) => {
                const s = lvlScale(k);
                const op = (1 - ramp(s, 2.6, 1.0)) * ramp(s, 0.05, 0.08);
                if (op <= 0.01) return null;
                const lg = k === 0 ? grow : 1;
                const LC = ["#ffffff", "#c9f4ff", "#8ee6ff", "#6fdcff", "#6fdcff"][Math.min(4, k)];
                return (
                  <g key={`lv${k}`} opacity={op} transform={`translate(${DIVE.px} ${DIVE.py + outY}) scale(${s}) translate(${-DIVE.px} ${-DIVE.py})`}>
                    {ORG.strands.map(([d, gid, kind, o], i) => {
                      if (kind === 2 && k > 0) return null;
                      const g = k === 0 ? ease((lg * 1.6) - (kind === 1 ? 0.6 : kind === 2 ? 0.3 : 0) - rnd(i) * 0.3) : 1;
                      if (g <= 0) return null;
                      return <path key={i} d={d} fill="none" stroke={mixC(LC, STRAND_X[i], 0.7 * tint)} strokeOpacity={o * (kind === 1 ? 0.8 : 1) * (1 + 0.5 * tint)} strokeWidth={kind === 1 ? 0.6 : 0.9} vectorEffect="non-scaling-stroke" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - g} />;
                    })}
                    {ORG.rings.map((R, i) => {
                      const g = k === 0 ? ease((lg * 1.5) - rnd(i + 40) * 0.5) : 1;
                      if (g <= 0) return null;
                      const out = k === 0 ? OUTS.findIndex((o) => o[0] === R.role) : -1;
                      const on = out >= 0 ? ramp(u, OUTS[out][3], 0.15) * (1 - ramp(u, T.fuse - 0.4, 0.3)) : 0;
                      const col = on > 0 ? OUTS[out][2] : mixC(LC, R.x, Math.min(1, 0.75 * tint + 0.4 * cellFlash(k, i)));
                      const fl = cellFlash(k, i);
                      const sc = 0.7 + 0.3 * g + 0.04 * fl + 0.12 * on * (1 - ramp(u, out >= 0 ? OUTS[out][3] + 0.15 : 0, 0.3));
                      return (
                        <g key={`r${i}`} transform={`translate(${R.x} ${R.y}) scale(${sc})`}>
                          {(fl > 0.05 || on > 0) && <circle r={R.r * 1.12} fill={col} opacity={0.09 * fl + 0.22 * on} />}
                          {R.L.map(([rx, ry, rot, a, ox, oy], j) => <ellipse key={j} cx={ox} cy={oy} rx={rx} ry={ry} transform={`rotate(${rot})`} fill="none" stroke={col} strokeOpacity={Math.min(1, a * g * (1 + 1.4 * fl + 1.6 * on))} strokeWidth={on > 0 ? 1.2 : 0.8} vectorEffect="non-scaling-stroke" />)}
                          <circle r={R.r} fill="none" stroke={col} strokeOpacity={0.55 * g} strokeWidth={(R.r > 60 ? 2.4 : 1.6) * Math.min(1.6, Math.max(0.7, s))} vectorEffect="non-scaling-stroke" />
                        </g>
                      );
                    })}
                    {ORG.strands.map(([d, gid, kind], i) => {
                      if (kind === 1 || rnd(i + 11 + k * 3) < 0.55) return null;
                      if (kind === 2 && k > 0) return null;
                      let p = -1, a = 0.07;
                      if (kind === 2) { const st = T.pour + 0.55 + (gid - 200) * 0.09 + rnd(i) * 1.0; p = (u - st) / 0.55; if (p > 1) p = (u - st - 0.9) / 0.55; }
                      else { const st = T.fire + k * 0.85 + rnd(i + 3) * 0.9; p = (u - st) / 0.5; if (p > 1) { p = (u - flashAt - rnd(i + 9) * 0.25) / 0.32; a = 0.1; } }
                      if (p <= 0 || p >= 1) return null;
                      return <path key={`p${i}`} d={d} fill="none" stroke={mixC("#e8fdff", STRAND_X[i], 0.6 * tint)} strokeWidth={2.4} vectorEffect="non-scaling-stroke" strokeLinecap="round" pathLength={1} strokeDasharray={`${a} ${1 + a}`} strokeDashoffset={a - p * (1 + a)} />;
                    })}
                    {k === 0 && ORG.tips.map(([x, y], i) => { const gl = ramp(u, T.pour + 0.3 + i * 0.05, 0.4) * (1 - ramp(u, T.fire + 0.4, 0.8)); return gl > 0 ? <circle key={`t${i}`} cx={x} cy={y} r={(5 + 3 * gl) / s} fill={CY} opacity={gl} /> : null; })}
                  </g>
                );
              })}
            </svg>
            {/* data tags of the level the camera is in */}
            {ORG.tags.map((tg, i) => {
              const [x, y] = toScreen(domK, tg.x, tg.y);
              if (x < 60 || x > 1020 || y < 330 || y > 1270) return null;
              const tagIn = domK === 0 ? 2.9 + tg.d : T.fire + domK * 0.85 - 0.3 + tg.d * 0.4;
              const ap = ramp(u, tagIn, 0.15) * (1 - ramp(Math.abs(z - domK), 0.3, 0.2)) * 0; if (ap <= 0) return null;
              const live = u > tagIn + 0.1 && u < 7.4;
              const fr = Math.floor(u * 30);
              const shown = live ? tg.t.replace(/\d/g, (c, kk) => String((Number(c) + ((fr * 7 + kk * 3 + i) % 10)) % 10)) : tg.t;
              const n = Math.ceil(shown.length * ramp(u, tagIn, 0.25));
              const box = tg.k === 0, num = tg.k === 1;
              return <div key={`g${i}`} style={{ position: "absolute", left: x, top: y, transform: "translate(-50%,-50%)", fontFamily: "Inter", fontWeight: 600, fontSize: 15, letterSpacing: 0.6, whiteSpace: "nowrap", padding: box || num ? "2px 6px" : 0, background: box ? "rgba(110,205,215,0.85)" : num ? "#ffffff" : "transparent", color: box ? "#04161a" : num ? "#06090c" : "rgba(110,205,215,0.95)", opacity: ap * 0.95 }}>{shown.slice(0, n)}</div>;
            })}
            {/* zoom streaks while diving / bursting out */}
            {(() => {
              const v = Math.abs(DIVE.z(u + 1 / 30) - DIVE.z(u)) * 30;
              if (v < 0.4) return null;
              return <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0, opacity: Math.min(0.5, (v - 0.4) * 0.25) }}>{Array.from({ length: 36 }).map((_, i) => { const a = (i / 36) * 6.283 + rnd(i) * 0.15, r1 = 260 + rnd(i + 2) * 200, r2 = r1 + 120 + 90 * Math.min(4, v); return <line key={i} x1={DIVE.px + Math.cos(a) * r1} y1={DIVE.py + Math.sin(a) * r1} x2={DIVE.px + Math.cos(a) * r2} y2={DIVE.py + Math.sin(a) * r2} stroke="#bdf3ff" strokeWidth={1.2} strokeOpacity={0.5} />; })}</svg>;
            })()}
          </div>
        );
      })()}
      {/* sweep removed */}
      {/* the frame */}
      <div style={{ position: "absolute", left: bx, top: by, width: bw, height: bh, borderRadius: 16 - 8 * kk, overflow: "hidden", opacity: lockOp * (1 - ramp(u, T.end - 0.3, 0.25)), background: scanning ? "transparent" : `rgba(0,0,0,${frameEdge})`, boxShadow: `0 0 ${50 * (1 - kk) + 8}px rgba(40,150,255,${0.35 * frameEdge * bgIn})` }}>
        <div style={{ position: "absolute", width: FW, height: FH, transform: `scale(${bw / FW}, ${bh / FH})`, transformOrigin: "0 0", opacity: 1 - ramp(u, T.fuse + 0.15, 0.3) }}>
          {imgOp > 0.01 && <div style={{ position: "absolute", width: FW, height: FH, opacity: Math.min(1, imgOp), background: "#000", clipPath: u > T.back - 0.1 ? `inset(0 0 ${100 * (1 - back)}% 0)` : scanning ? `inset(0 0 ${100 * (1 - scP)}% 0)` : undefined }}>
            <NNFrame w={FW} px={0} ed={0} sh={0} ob={u > 9.5 ? 1 : 0} obT={obT} noLabel />
          </div>}
          {u > T.back - 0.1 && back < 1 && <div style={{ position: "absolute", left: 0, top: FH * back - 3, width: FW, height: 6, background: CY, boxShadow: `0 0 24px ${CY}`, opacity: 0.9 }} />}
          {/* lock-on scan line */}
          {scanning && scP > 0 && scP < 1 && (() => {
            const y = FH * scP, fade = 1 - ramp(scP, 0.9, 0.1);
            return <>
              {/* raw side below the beam: faint cyan wash + noise lines, still being read */}
              <div style={{ position: "absolute", left: 0, top: y, width: FW, height: FH - y, background: "linear-gradient(180deg, rgba(80,220,255,0.10), rgba(80,220,255,0.0) 140px)" }} />
              {/* trail: digitising pixel grid + scanlines, fading up */}
              <div style={{ position: "absolute", left: 0, top: y - 150, width: FW, height: 150, opacity: fade,
                background: "linear-gradient(0deg, rgba(80,220,255,0.38), rgba(80,220,255,0.10) 45%, rgba(80,220,255,0) 100%)" }} />
              <div style={{ position: "absolute", left: 0, top: y - 90, width: FW, height: 90, opacity: 0.85 * fade, mixBlendMode: "screen",
                backgroundImage: "radial-gradient(circle, rgba(170,240,255,0.9) 1.6px, transparent 2.2px)", backgroundSize: "10px 10px",
                WebkitMaskImage: "linear-gradient(0deg, #000, transparent)", maskImage: "linear-gradient(0deg, #000, transparent)" }} />
              <div style={{ position: "absolute", left: 0, top: y - 150, width: FW, height: 150, opacity: 0.5 * fade,
                backgroundImage: "repeating-linear-gradient(0deg, rgba(200,245,255,0.35) 0 1px, transparent 1px 4px)",
                WebkitMaskImage: "linear-gradient(0deg, #000, transparent)", maskImage: "linear-gradient(0deg, #000, transparent)" }} />
              {/* the beam: hot white core + cyan glow */}
              <div style={{ position: "absolute", left: 0, top: y - 9, width: FW, height: 18, opacity: fade, background: "linear-gradient(180deg, transparent, rgba(80,220,255,0.55), transparent)", filter: "blur(4px)" }} />
              <div style={{ position: "absolute", left: 0, top: y - 1.5, width: FW, height: 3, opacity: fade, background: "linear-gradient(90deg, rgba(80,220,255,0.2), #eaffff 18%, #ffffff 50%, #eaffff 82%, rgba(80,220,255,0.2))", boxShadow: `0 0 18px 3px ${CY}, 0 0 50px 8px rgba(40,150,255,0.6)` }} />
              {/* edge markers riding the beam */}
              {[0, 1].map((r) => <div key={r} style={{ position: "absolute", top: y - 9, [r ? "right" : "left"]: 0, width: 0, height: 0, opacity: fade,
                borderTop: "9px solid transparent", borderBottom: "9px solid transparent", [r ? "borderRight" : "borderLeft"]: `14px solid ${CY}` } as React.CSSProperties} />)}
              {/* readout */}
              <div style={{ position: "absolute", right: 22, top: Math.max(8, y - 62), opacity: fade, fontFamily: "Inter", fontWeight: 700, fontSize: 30, letterSpacing: 2,
                color: "#031018", background: CY, padding: "6px 14px", borderRadius: 6, boxShadow: `0 0 16px ${CY}` }}>SCANNING {String(Math.round(scP * 100)).padStart(2, "0")}%</div>
            </>;
          })()}
          {/* scan complete: quick bright pass over the whole frame */}
          {u > SC0 + 0.7 && u < SC0 + 0.95 && <div style={{ position: "absolute", inset: 0, background: "rgba(150,235,255,1)", mixBlendMode: "screen", opacity: 0.12 * (1 - ramp(u, SC0 + 0.7, 0.2)) }} />}
        </div>
        {fz > 0 && <Sequence from={Math.round(S.car * 30) - CAR_F0} durationInFrames={160} layout="none"><OffthreadVideo src={staticFile("screen_fsd2.mp4")} muted style={{ position: "absolute", width: bw, height: bh, opacity: ramp(u, T.fuse + 0.1, 0.35) }} /></Sequence>}
      </div>
      {/* the 8 camera views fly into the panel as it becomes the 3D map */}
      {u > T.fuse - 0.1 && u < T.shrink + 0.15 && FEEDS.map((f, i) => {
        const a = (i / 8) * Math.PI * 2 - Math.PI / 2, q = ease((u - (T.fuse - 0.1) - i * 0.03) / 0.65);
        const cx = W / 2 + Math.cos(a) * 560 * (1 - q), cy = PY + PH / 2 + Math.sin(a) * 640 * (1 - q);
        const ww = 250 * (1 - 0.8 * q), hh = (ww * 9) / 16;
        const op = ramp(u, T.fuse - 0.1 + i * 0.03, 0.12) * (1 - ramp(q, 0.78, 0.22));
        return <div key={`fd${i}`} style={{ position: "absolute", left: cx - ww / 2, top: cy - hh / 2, width: ww, height: hh, borderRadius: 8, overflow: "hidden", border: "1.5px solid rgba(80,220,255,0.7)", boxShadow: "0 0 18px rgba(40,150,255,0.45)", opacity: op }}><Img src={staticFile(`feed_${i}.jpg`)} style={{ width: ww, height: hh }} /></div>;
      })}
      {/* Figma panel overlay: brackets + camera tag */}
      {(() => {
        const k2 = bw / 900, snap = 1 + 0.12 * (1 - ease((u - T.lock) / 0.22));
        const op = lockOp * Math.max(1 - b, back) * (1 - ramp(u, T.fuse - 0.1, 0.25));
        if (op <= 0.01) return null;
        const pw = 980 * k2 * snap, ph = 586 * (bh / 506) * snap;
        return <Img src={staticFile("fk/panel.png")} style={{ position: "absolute", left: bx + bw / 2 - pw / 2, top: by + bh / 2 - ph / 2, width: pw, height: ph, opacity: op }} />;
      })()}
      {/* white flash at the freeze */}
      <AbsoluteFill style={{ background: "#dff6ff", opacity: 0.14 * (1 - ramp(u, -0.04, 0.14)) * ramp(u, -0.1, 0.06), mixBlendMode: "screen" }} />
      {/* shockwave */}
      {shock > 0 && shock < 1 && <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}><circle cx={FX + 221 * FW / 960} cy={FY + 300 * FH / 540} r={40 + 900 * ease(shock)} fill="none" stroke={CY} strokeWidth={6 * (1 - shock)} opacity={0.8 * (1 - shock)} /></svg>}
      {/* the dots */}
      {u > T.brk && u < T.pour + 2.4 && (
        <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
          {DOTS.c.map((col, i) => {
            const c = i % DOTS.w, r = Math.floor(i / DOTS.w);
            const hx0 = FX + (c + 0.5) * cw, hy0 = FY + (r + 0.5) * ch;
            const dist = Math.hypot(hx0 - (FX + 221 * FW / 960), hy0 - (FY + 300 * FH / 540));
            const bi = ease((u - T.brk - dist / 1400) / 1.0);         // shatter ripples out from the pedestrian
            const spread = 1 + 0.08 * bi, wob = bi * 3 * Math.sin(u * 2.2 + rnd(i) * 6.28);
            const hx = 540 + (hx0 - 540) * spread + wob, hy = FY + FH / 2 + (hy0 - FY - FH / 2) * spread + wob * 0.6;
            const d = ((DOTS.h - 1 - r) / DOTS.h) * 0.8 + rnd(i) * 0.6;
            const qq = (u - T.pour - d) / 0.75, q = ease(qq), q0 = ease(qq - 0.12);
            if (q >= 1) return null;
            let bt = 0, bd = 1e9; for (let t = 0; t < ORG.tips.length; t++) { const dd = Math.hypot(ORG.tips[t][0] - hx0, ORG.tips[t][1] - hy0) * (0.6 + rnd(i * 7 + t)); if (dd < bd) { bd = dd; bt = t; } }
            const nx = ORG.tips[bt][0], ny = ORG.tips[bt][1];
            const sw = Math.sin(Math.PI * q) * 60 * (rnd(i + 5) - 0.5);
            const x = hx + (nx - hx) * q + sw, y = hy + (ny - hy) * q * q;
            const R = (cw * 0.72) * (1 - bi) + (cw * 0.3) * bi, rr = R * (1 - 0.55 * q);
            const op = Math.min(1, (u - T.brk) / 0.25) * (1 - ramp(q, 0.82, 0.18));
            if (q > 0.02 && q < 0.98) {
              const x0 = hx + (nx - hx) * q0 + Math.sin(Math.PI * q0) * 60 * (rnd(i + 5) - 0.5), y0 = hy + (ny - hy) * q0 * q0;
              return <line key={i} x1={x0} y1={y0} x2={x} y2={y} stroke={col} strokeWidth={rr * 2} strokeLinecap="round" opacity={op} />;
            }
            return <circle key={i} cx={x} cy={y} r={rr} fill={col} opacity={op} />;
          })}
        </svg>
      )}
      {/* the other 7 cameras: fly in under the front camera, shatter, and pour in too */}
      {u > 0.5 && u < T.pour + 2.4 && FEED_DOTS.map((cols, fi) => {
        const row = fi < 4 ? 0 : 1, col = fi < 4 ? fi : fi - 4;
        const fw = 210, fh = 118, gx = row === 0 ? 90 + col * 230 : 205 + col * 230, gy = row === 0 ? 885 : 1030;
        const inQ = backOut((u - 0.55 - fi * 0.05) / 0.5);
        const fromX = gx + (col - 1.5) * 260, fromY = gy + 520;
        const x0 = fromX + (gx - fromX) * inQ, y0 = fromY + (gy - fromY) * inQ;
        const brkAt = 1.45 + fi * 0.06, bi0 = ease((u - brkAt) / 0.7);
        const panelOp = ramp(u, 0.55 + fi * 0.05, 0.2) * (1 - ramp(u, brkAt, 0.45));
        const cw2 = fw / 24, ch2 = fh / 14;
        return (
          <React.Fragment key={`fdd${fi}`}>
            {panelOp > 0.01 && <div style={{ position: "absolute", left: x0, top: y0, width: fw, height: fh, borderRadius: 8, overflow: "hidden", border: "1.5px solid rgba(80,220,255,0.75)", boxShadow: "0 0 16px rgba(40,150,255,0.4)", opacity: panelOp }}>
              <Img src={staticFile(`feed_${fi + 1}.jpg`)} style={{ width: fw, height: fh }} />
              <div style={{ position: "absolute", left: 6, top: 5, padding: "1px 6px", borderRadius: 4, background: "rgba(3,8,13,0.75)", fontFamily: "Inter", fontWeight: 700, fontSize: 18, letterSpacing: 1, color: "#ffffff" }}>{FEEDS[fi + 1].label}</div>
            </div>}
            {u > brkAt && <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
              {cols.map((colr, i) => {
                const c = i % 24, r = Math.floor(i / 24);
                const hx0 = gx + (c + 0.5) * cw2, hy0 = gy + (r + 0.5) * ch2;
                const wob = bi0 * 3 * Math.sin(u * 2.4 + rnd(i + fi * 97) * 6.28);
                const hx = hx0 + (hx0 - (gx + fw / 2)) * 0.12 * bi0 + wob, hy = hy0 + (hy0 - (gy + fh / 2)) * 0.12 * bi0 + wob * 0.6;
                const d = rnd(i + fi * 31) * 0.9 + fi * 0.04;
                const qq = (u - T.pour - 0.15 - d) / 0.75, q = ease(qq), q0 = ease(qq - 0.12);
                if (q >= 1) return null;
                let bt = 0, bd = 1e9; for (let t = 0; t < ORG.tips.length; t++) { const dd = Math.hypot(ORG.tips[t][0] - hx0, ORG.tips[t][1] - hy0) * (0.6 + rnd(i * 7 + t + fi)); if (dd < bd) { bd = dd; bt = t; } }
                const nx = ORG.tips[bt][0], ny = ORG.tips[bt][1], swv = (rnd(i + 5 + fi) - 0.5) * 60;
                const x = hx + (nx - hx) * q + Math.sin(Math.PI * q) * swv, y = hy + (ny - hy) * q * q;
                const R = cw2 * 0.7 * (1 - bi0) + cw2 * 0.3 * bi0, rr = R * (1 - 0.5 * q);
                const op = Math.min(1, (u - brkAt) / 0.25) * (1 - ramp(q, 0.82, 0.18));
                if (q > 0.02 && q < 0.98) { const xa = hx + (nx - hx) * q0 + Math.sin(Math.PI * q0) * swv, ya = hy + (ny - hy) * q0 * q0; return <line key={i} x1={xa} y1={ya} x2={x} y2={y} stroke={colr} strokeWidth={rr * 2} strokeLinecap="round" opacity={op} />; }
                return <circle key={i} cx={x} cy={y} r={rr} fill={colr} opacity={op} />;
              })}
            </svg>}
          </React.Fragment>
        );
      })}
      {/* A: a window into what each layer sees, one step per zoom level: outlines -> parts -> whole objects */}
      {u > 4.75 && u < 6.75 && (() => {
        const steps = [4.85, 5.4, 5.95], st = u < steps[1] ? 0 : u < steps[2] ? 1 : 2;
        const cols = ["#8ceaff", "#ff7ad9", "#ffffff"];
        const inO = ramp(u, 4.8, 0.2), outO = 1 - ramp(u, 6.4, 0.3);
        const since = u - steps[st], pop = 1 + 0.06 * Math.exp(-since * 9) * (st > 0 || since < 0.3 ? 1 : 0);
        const flash = Math.max(0, 1 - since / 0.18) * (st > 0 ? 1 : 0);
        const w = 600, h = 338, cx = DIVE.px, cy = DIVE.py;
        const sc = (0.85 + 0.15 * ease((u - 4.8) / 0.3)) * pop * (1 - 0.15 * ramp(u, 6.4, 0.3));
        return (
          <div style={{ position: "absolute", left: cx - w / 2, top: cy - h / 2, width: w, height: h, transform: `scale(${sc})`, opacity: inO * outO }}>
            <div style={{ position: "absolute", inset: -60, borderRadius: 60, background: "radial-gradient(closest-side, rgba(3,7,12,0.85), rgba(3,7,12,0))" }} />
            <div style={{ position: "absolute", inset: 0, borderRadius: 26, overflow: "hidden", border: `3px solid ${cols[st]}`, boxShadow: `0 0 34px ${cols[st]}88, inset 0 0 30px rgba(0,0,0,0.6)`, background: "#000" }}>
              <NNFrame w={w} px={0} ed={st === 0 ? 1 : 0} sh={st === 1 ? 1 : 0} ob={st === 2 ? 1 : 0} small />
              <div style={{ position: "absolute", inset: 0, background: "#fff", opacity: 0.5 * flash }} />
            </div>
          </div>
        );
      })()}
      {/* recognition moment: dots pull together into what the network recognised, then sink into the output cells */}
      {u > 6.5 && u < 10.4 && (
        <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
          <defs><filter id="rglow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6" /></filter><radialGradient id="rhalo"><stop offset="0" stopColor="#03070c" stopOpacity="0.92" /><stop offset="0.65" stopColor="#03070c" stopOpacity="0.7" /><stop offset="1" stopColor="#03070c" stopOpacity="0" /></radialGradient></defs>
          {REC.map((rc, j) => {
            const fs = OUTS[j][3] - 0.45;
            const [ex, ey] = cellXY(j, u);
            const grp = rc.pts.map(([px, py], i) => {
              const tx = rc.x + (px - 200) * rc.s, ty = rc.y + (py - 200) * rc.s;
              const a = rnd(i * 3 + j * 101) * 6.283, rr = 40 + rnd(i * 5 + j) * 170;
              const sx = 600 + Math.cos(a) * rr, sy = 1045 + Math.sin(a) * rr * 0.8;
              const fq = ease((u - 6.55 - rnd(i + j * 17) * 0.4) / 0.5);
              const lq = ease((u - fs - rnd(i + j * 23) * 0.12) / 0.38);
              const shim = 1.5 * Math.sin(u * 7 + i);
              let x = sx + (tx - sx) * fq + shim * (1 - lq), y = sy + (ty - sy) * fq;
              x = x + (ex + (tx - rc.x) * 0.1 - x) * lq; y = y + (ey + (ty - rc.y) * 0.1 - y) * lq;
              const col = rc.key === "light" && Math.hypot(px - 200, py - 85) < 34 ? "#ff5a5a" : rc.col;
              return { x, y, col, op: fq * (1 - ramp(lq, 0.85, 0.15)) };
            });
            const form = ease((u - 6.5) / 0.5), sink = ease((u - fs) / 0.4);
            const hx = rc.x + (ex - rc.x) * sink, hy = rc.y + (ey - rc.y) * sink, hs = 1 - 0.75 * sink;
            const sock = ramp(u, fs - 0.15, 0.2) * (1 - ramp(u, fs + 0.75, 0.35));
            return (
              <g key={rc.key}>
                {/* dark halo so the silhouette reads cleanly over the network */}
                <ellipse cx={hx} cy={hy} rx={175 * rc.s / 0.7 * hs} ry={190 * rc.s / 0.7 * hs} fill="url(#rhalo)" opacity={form * (1 - sink * 0.6)} />
                {/* target socket: the output node it drops into */}
                {sock > 0 && <circle cx={ex} cy={ey} r={46 + 10 * (1 - sock)} fill="none" stroke={rc.col} strokeWidth={3} opacity={sock} />}
                {sock > 0 && <circle cx={ex} cy={ey} r={46} fill={rc.col} opacity={0.18 * sock} />}
                <g filter="url(#rglow)" opacity={0.9}>{grp.map((p, i) => i % 2 ? null : <circle key={i} cx={p.x} cy={p.y} r={3.4} fill={p.col} opacity={p.op} />)}</g>
                {grp.map((p, i) => <circle key={i} cx={p.x} cy={p.y} r={2.3} fill={i % 5 ? p.col : "#ffffff"} opacity={p.op} />)}
              </g>
            );
          })}
        </svg>
      )}
      {/* subtitle band: keep the caption area clean of network graphics */}
      <div style={{ position: "absolute", left: 0, top: CAP_Y - 90, width: W, height: 330, opacity: bgOp,
        background: "linear-gradient(180deg, rgba(4,8,13,0) 0px, rgba(4,8,13,0.93) 80px, rgba(4,8,13,0.93) 230px, rgba(4,8,13,0) 330px)" }} />
      {/* answer chips (Figma): pop out of the output node, fly onto the object */}
      {u > 8.9 && u < T.fuse + 0.2 && OUTS.map(([lab, chip, col, at], j) => {
        const box = NN_BOX.find((bb) => String(bb[4]) === lab); if (!box) return null;
        const [x0, y0] = box as number[]; const k = FW / 960;
        const pop = backOut((u - at) / 0.22); if (u < at) return null;
        const q = ease((u - at - 0.28) / 0.45);
        const [pw0, ph0] = CHIP_PX[chip];
        const s = 0.36 * (1 - q) + 0.25 * q;              // display scale of the 2x png
        const oc = outCell(j), zs = Math.pow(DIVE.m, -DIVE.z(u)), oy = 60 * ease((u - 8.0) / 0.8), sx = DIVE.px + zs * (oc.x - DIVE.px), sy = DIVE.py + zs * (oc.y - DIVE.py) + oy;
        const ex = Math.min(FX + x0 * k + (pw0 * 0.25) / 2 - 12, FX + FW - (pw0 * 0.25) / 2 - 6), ey = Math.max(FY + 26, FY + y0 * k - (ph0 * 0.25) / 2 + 4);
        const w = pw0 * s * pop, h = ph0 * s * pop;
        const cx = Math.min(W - w / 2 - 8, Math.max(w / 2 + 8, sx + (ex - sx) * q)), cy = Math.min(CAP_Y - h / 2 - 50, sy + (ey - sy) * q - 160 * Math.sin(Math.PI * q));
        const out = 1 - ramp(u, T.fuse - 0.1, 0.25);
        return (
          <React.Fragment key={lab}>
            {q > 0 && q < 1 && <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}><line x1={sx} y1={sy} x2={cx} y2={cy} stroke={col} strokeWidth={3} strokeOpacity={0.6 * (1 - q)} /></svg>}
            <Img src={staticFile(`fk/${chip}.png`)} style={{ position: "absolute", left: cx - w / 2, top: cy - h / 2, width: w, height: h, opacity: out }} />
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------- the "virtual camera" marker in scene 2
const VirtualCam: React.FC<{ t: number }> = ({ t }) => {
  const op = ramp(t, 5.3, 0.4) * (1 - ramp(t, 8.6, 0.3));
  if (op <= 0) return null;
  const pulse = 0.6 + 0.4 * Math.sin(t * 6);
  return (
    <div style={{ position: "absolute", left: 0, top: 560, width: W, opacity: op, textAlign: "center" }}>
      <svg width={180} height={120} style={{ display: "block", margin: "0 auto" }}>
        <rect x={20} y={25} width={110} height={70} rx={14} fill="none" stroke={CY} strokeWidth={3} strokeDasharray="10 8" />
        <polygon points="130,48 165,32 165,88 130,72" fill="none" stroke={CY} strokeWidth={3} strokeDasharray="8 6" />
        <circle cx={75} cy={60} r={18} fill="none" stroke={CY} strokeWidth={3} opacity={pulse} />
        <line x1={10} y1={110} x2={170} y2={10} stroke="#ff5a5a" strokeWidth={4} />
      </svg>
      <div style={{ marginTop: 10, display: "inline-block", fontFamily: "Inter", fontWeight: 600, fontSize: 22, letterSpacing: 2, color: "#eef3f8", padding: "6px 12px", background: "rgba(8,12,18,0.72)", border: "1px solid rgba(255,255,255,0.22)", borderRadius: 8 }}>NO REAL CAMERA UP HERE</div>
    </div>
  );
};

// ---------- live HUD strip (WHOOP BPM strip, Tesla version)
const OBJ_T = [0.6, 1.2, 1.9, 4.0];
const hudState = (t: number): [string, string, string] => {
  if (t < S.s2) return ["38", "KM/H", "LIVE"];
  if (t < S.s3a) return ["38", "KM/H", "VIRTUAL VIEW"];
  if (t < S.s4) return [String([0,1,2,3,4,5,6,7].filter((i) => (t - S.s3a) * 3.5 / 3.0 >= 0.22 + i * 0.06).length), "CAMERAS", "360° COVERAGE"];
  if (t < S.s3b) return [String([0.15, 0.4, 0.7, 2.2].filter((x) => t - S.s4 >= x).length), "OBJECTS", "TRACKED"];
  if (t < S.car + 1.5) return ["8→1", "VIEWS", "NEURAL NET"];
  if (t < S.s5) return ["8→1", "VIEWS", "3D MAP"];
  if (t < S.s6) return [String(Math.round(60 - 20 * ramp(t - S.s5, 0.3, 3))), "M", "RIGHT TURN AHEAD"];
  return ["38", "KM/H", "AI VIEW"];
};
const Hud: React.FC<{ t: number }> = ({ t }) => {
  const [num, unit, tag] = hudState(t);
  const op = ramp(t, TITLE_END - 0.1, 0.4) * (1 - ramp(t, S.end - 0.3, 0.4));
  if (op <= 0) return null;
  const y = 225, x0 = 70, x1 = 520, y2 = y + 70;
  const scroll = (t * 60) % 18;
  const ticks = []; for (let i = 0; i < 30; i++) { const x = x0 + i * 18 - scroll; if (x < x0 || x > x1) continue; const big = (i % 6) === 0; ticks.push(<line key={i} x1={x} x2={x} y1={y2 - (big ? 11 : 5)} y2={y2 + (big ? 11 : 5)} stroke={big ? CY : "rgba(90,200,140,0.8)"} strokeWidth={big ? 3 : 2} />); }
  const head = x0 + ((t % 6) / 6) * (x1 - x0);
  return (
    <div style={{ position: "absolute", inset: 0, opacity: op }}>
      <div style={{ position: "absolute", left: x0, top: y - 40, fontFamily: "Inter", display: "flex", alignItems: "baseline", gap: 10 }}>
        <span style={{ fontWeight: 700, fontSize: 60, color: "white", textShadow: "0 2px 14px rgba(0,0,0,0.6)" }}>{num}</span>
        <span style={{ fontWeight: 700, fontSize: 28, color: "#c9d2dc", letterSpacing: 1.5, textShadow: "0 2px 10px rgba(0,0,0,0.7)" }}>{unit}</span>
        <span style={{ fontWeight: 700, fontSize: 26, color: CY, letterSpacing: 1.5, marginLeft: 10, padding: "3px 12px", borderRadius: 8, background: "rgba(5,12,20,0.7)", border: "1px solid rgba(80,220,255,0.5)" }}>{tag}</span>
      </div>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <line x1={x0} x2={x1} y1={y2} y2={y2} stroke="rgba(255,255,255,0.25)" strokeWidth={1.5} />
        {ticks}
        <circle cx={head} cy={y2} r={5} fill="white" />
      </svg>
    </div>
  );
};

const Watermark: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ position: "absolute", left: 60, top: 935, opacity: 0.42 * ramp(t, TITLE_END - 0.1, 0.4) * (1 - ramp(t, S.end - 0.3, 0.3)) * (1 - ramp(t, S.s3b + 2.3, 0.3) * (1 - ramp(t, S.car + 0.3, 0.4))), mixBlendMode: "screen", display: "flex", alignItems: "center", gap: 10, fontFamily: "Inter", fontWeight: 600, fontSize: 26, color: "white", whiteSpace: "nowrap" }}>
    <img src={staticFile("logo_invisitech.png")} style={{ width: 38, height: 38, objectFit: "contain" }} />TheInvisiTech
  </div>
);

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const u = t - S.end; if (u < 0) return null;
  const a = ramp(u, 0, 0.4), b = ramp(u, 0.05, 0.3), c = ramp(u, 1.85, 0.35), lp = backOut((u - 1.85) / 0.4);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: "rgba(4,6,10,0.9)", opacity: a }} />
      {/* the car on its own (no card): driving, lane dashes streaming past, headlights ahead */}
      {(() => {
        const cw = 420, ch = 567, cx = W / 2, cy = 600 + 30 * (1 - a) - 10 * Math.sin(u * 2.2), off = (u * 520) % 120;
        return (
          <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, opacity: a, WebkitMaskImage: "radial-gradient(ellipse 380px 470px at 540px 560px, #000 55%, transparent 100%)", maskImage: "radial-gradient(ellipse 380px 470px at 540px 560px, #000 55%, transparent 100%)" }}>
            {[-1, 1].map((sd) => Array.from({ length: 9 }).map((_, i) => (
              <div key={`${sd}${i}`} style={{ position: "absolute", left: cx + sd * 235 - 5, top: 170 + i * 120 + off - 120, width: 10, height: 62, borderRadius: 5, background: "rgba(225,235,245,0.55)" }} />
            )))}
            {[-1, 1].map((sd) => (
              <div key={`b${sd}`} style={{ position: "absolute", left: cx + sd * 62 - 110, top: cy - ch / 2 - 200, width: 220, height: 290, filter: "blur(14px)" }}>
                <div style={{ position: "absolute", inset: 0, clipPath: "polygon(42% 100%, 58% 100%, 100% 0, 0 0)", background: "linear-gradient(0deg, rgba(215,232,255,0.38), rgba(215,232,255,0) 90%)" }} />
              </div>
            ))}
            <div style={{ position: "absolute", left: cx - cw / 2 - 20, top: cy - ch / 2 + 10, width: cw + 40, height: ch, borderRadius: "50%", background: "rgba(0,0,0,0.55)", filter: "blur(22px)" }} />
            <img src={staticFile("car_cut.png")} style={{ position: "absolute", left: cx - cw / 2, top: cy - ch / 2, width: cw, height: ch }} />
            {/* AI scan: cyan outline revealed top-down, then a lock */}
            {(() => { const sp = ease((u - 0.15) / 0.9); return sp > 0 && <>
              <img src={staticFile("car_cut.png")} style={{ position: "absolute", left: cx - cw / 2, top: cy - ch / 2, width: cw, height: ch, clipPath: `inset(0 0 ${100 * (1 - sp)}% 0)`, filter: "brightness(0.35) drop-shadow(0 0 2px #50dcff) drop-shadow(0 0 8px rgba(80,220,255,0.7))", opacity: 0.9 - 0.45 * ramp(u, 1.2, 0.5) }} />
              {sp < 1 && <div style={{ position: "absolute", left: cx - cw / 2 - 30, top: cy - ch / 2 + ch * sp - 2, width: cw + 60, height: 3, background: CY, boxShadow: `0 0 18px 3px ${CY}`, opacity: 0.85 }} />}
            </>; })()}
          </div>
        );
      })()}
      {/* lock brackets around the car once the scan completes */}
      {(() => { const lk = ease((u - 1.0) / 0.3); if (lk <= 0) return null; const cw2 = 215 * (1 + 0.15 * (1 - lk)), ch2 = 285 * (1 + 0.15 * (1 - lk)), cx = W / 2, cy = 590 - 10 * Math.sin(u * 2.2), L = 46;
        return <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0, opacity: lk * 0.9, filter: "drop-shadow(0 0 6px rgba(80,220,255,0.5))" }}>{[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([dx, dy], j) => { const px = cx + dx * cw2, py = cy + dy * ch2; return <polyline key={j} points={`${px},${py - dy * L} ${px},${py} ${px - dx * L},${py}`} fill="none" stroke={CY} strokeWidth={3.5} strokeLinecap="round" />; })}</svg>; })()}
      {/* the final statement, word by word with the voice */}
      <div style={{ position: "absolute", top: 905, width: W, textAlign: "center", fontFamily: "Inter", fontWeight: 600, fontSize: 40, letterSpacing: 3, color: "rgba(200,210,222,0.8)", opacity: b * (1 - 0.35 * ramp(u, 0.3, 0.4)), transform: `translateY(${14 * (1 - b)}px)` }}>IT'S NOT A CAMERA FEED.</div>
      <div style={{ position: "absolute", top: 975, width: W, textAlign: "center", fontFamily: "Inter", fontWeight: 700, fontSize: 70, lineHeight: 1.1, letterSpacing: -0.5 }}>
        {[["IT'S", 0.12], ["HOW", 0.33], ["AI", 0.52]].map(([w, at], i) => { const q = ramp(u, at as number, 0.25); return <span key={i} style={{ display: "inline-block", marginRight: 18, color: w === "AI" ? CY : "white", opacity: q, transform: `translateY(${16 * (1 - q)}px)`, textShadow: w === "AI" ? "0 0 22px rgba(80,220,255,0.55)" : undefined }}>{w}</span>; })}
        <br />
        {[["UNDERSTANDS", 0.75], ["THE", 1.28], ["WORLD.", 1.45]].map(([w, at], i) => { const q = ramp(u, at as number, 0.25); return <span key={i} style={{ display: "inline-block", marginRight: 16, color: CY, opacity: q, transform: `translateY(${16 * (1 - q)}px)`, textShadow: "0 0 22px rgba(80,220,255,0.45)" }}>{w}</span>; })}
      </div>
      <div style={{ position: "absolute", top: 1170, width: W, textAlign: "center", opacity: c, fontFamily: "Inter", transform: `translateY(${18 * (1 - c)}px)` }}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 14 }}>
          <div style={{ position: "relative", display: "flex", alignItems: "center", height: 112, paddingRight: 44, borderRadius: 56, background: "linear-gradient(90deg, rgba(20,17,47,0.55), rgba(24,30,44,0.35))", backdropFilter: "blur(14px)", boxShadow: "inset 0 0 0 1px rgba(120,200,255,0.16), 0 18px 50px rgba(0,0,0,0.45)", transform: `translateY(${16 * (1 - c)}px)` }}>
            <div style={{ width: 112, height: 112, borderRadius: 56, background: "radial-gradient(circle at 50% 45%, #1d1946, #120f2c)", display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 0 0 1px rgba(120,200,255,0.18), 0 0 30px rgba(36,214,240,0.22)", transform: `scale(${u < 0.4 ? 0 : lp})` }}>
              <img src={staticFile("logo_invisitech.png")} style={{ width: 82, height: 82, objectFit: "contain", transform: `rotate(${-25 * (1 - Math.min(1, lp))}deg)` }} />
            </div>
            <span style={{ marginLeft: 22, fontWeight: 700, fontSize: 50, color: "white", letterSpacing: -0.3, textShadow: "0 3px 14px rgba(0,0,0,0.5)" }}>@TheInvisiTech</span>
          </div>
        </div>
        <div style={{ marginTop: 8, fontWeight: 500, fontSize: 27, color: GREY }}>Tech Behind Everyday Life</div>
        <div style={{ margin: "34px auto 0", width: 280, height: 72, borderRadius: 36, background: "#e62828", color: "white", fontWeight: 700, fontSize: 31, lineHeight: "72px", transform: `scale(${1 + 0.04 * Math.sin(u * 5) * ramp(u, 2.4, 0.3)})` }}>Subscribe</div>
      </div>
    </AbsoluteFill>
  );
};

// per-scene extra camera push (WHOOP: every shot moves)
const PUSH: [number, number, number, number, number][] = [ // start, end, from, to, originY
  [S.s1, S.s2, 1.0, 1.06, 1150], [S.s2, S.s3a, 1.0, 1.04, 1000], [S.s3a, S.s4, 1.0, 1.03, 1190],
  [S.s4, S.s3b, 1.0, 1.04, 1000], [S.s3b, S.car, 1.0, 1.0, 950], [S.car, S.s5, 1.0, 1.02, 950], [S.s5, S.s6, 1.0, 1.04, 700], [S.s6, S.out, 1.04, 1.0, 1000],
];

const AiChip: React.FC<{ t: number }> = ({ t }) => {
  const on = (a: number, b: number) => Math.min(ramp(t, a, 0.4), 1 - ramp(t, b - 0.3, 0.3));
  const op = Math.max(on(7.0, 10.4), on(13.6, S.s3b - 0.8), on(S.s5 + 0.2, S.end));
  if (op <= 0.001) return null;
  const label = t < 10.4 || t >= S.s6 ? "AI VISUALIZATION · NOT A REAL CAMERA" : "AI VISUALIZATION";
  return (
    <div style={{ position: "absolute", top: 512, width: W, textAlign: "center", opacity: op }}>
      <span style={{ display: "inline-flex", alignItems: "center", gap: 10, fontFamily: "Inter", fontWeight: 700, fontSize: 24, letterSpacing: 2, color: CY,
        padding: "8px 16px", borderRadius: 20, background: "rgba(6,12,18,0.7)", border: "1px solid rgba(80,220,255,0.45)" }}>
        <span style={{ width: 8, height: 8, borderRadius: 4, background: CY, opacity: 0.6 + 0.4 * Math.sin(t * 5) }} />{label}
      </span>
    </div>
  );
};

export const TeslaV3: React.FC<{ base?: string; aiChip?: boolean }> = ({ base = "base_v3.mp4", aiChip = true }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const seg = PUSH.find((p) => t >= p[0] && t < p[1]) || PUSH[PUSH.length - 1];
  const sc = interpolate(t, [seg[0], seg[1]], [seg[2], seg[3]], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const ty = t >= S.s5 - 0.4 && t < S.s6 + 0.4 ? -250 * ramp(t, S.s5 - 0.4, 0.5) * (1 - ramp(t, S.s6, 0.4)) : 0;
  const flash = Math.max(1 - Math.abs(t - S.s2) / 0.35, 0) ;
  return (
    <AbsoluteFill style={{ background: "#05070a" }}>
      <AbsoluteFill style={{ transform: `translateY(${ty}px) scale(${sc})`, transformOrigin: `540px ${seg[4]}px` }}>
        <AbsoluteFill style={PULL.style(t)}>
        <AbsoluteFill style={{ filter: `brightness(${t < S.s3a ? 1.08 : (t >= S.s4 && t < S.s3b) || (t >= S.s5 && t < S.s6) ? 1.0 : 0.84}) contrast(1.12) saturate(1.05)` }}>
          <OffthreadVideo src={staticFile(base)} muted />
        </AbsoluteFill>
        {t >= S.s3a && t < S.s4 && <CamScene u={(t - S.s3a) * 3.5 / 3.0} />}
        {t >= S.car && t < S.s5 && <WindshieldMotion u={(t - S.car) / CAR_K + CAR_F0 / 30} />}
        {t >= S.car && t < S.s5 && <CarScreenOverlay t={t} />}
        </AbsoluteFill>
        {t >= S.s6 && <AIScene u={t - S.s6} />}
        <Callouts t={t} />
      </AbsoluteFill>
      {/* grade: vignette + top/bottom shades for type */}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 62% 55% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%)" }} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(3,5,8,0.92) 0px, rgba(3,5,8,0.65) 330px, rgba(3,5,8,0) 620px, rgba(3,5,8,0) 1120px, rgba(3,5,8,0.62) 1300px, rgba(3,5,8,0.78) 1480px, rgba(3,5,8,0.92) 1920px)" }} />
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 55%, rgba(120,220,255,${0.16 * flash}) 0%, rgba(80,220,255,${0.08 * flash}) 45%, rgba(0,0,0,0) 80%)` }} />
      {t >= S.s3b - 0.8 && t < S.s5 && <NNExplainer u={t - S.s3b} />}
      <VirtualCam t={t} />
      <HookTitle t={t} />
      {aiChip && <AiChip t={t} />}
      <Hud t={t} />
      <Watermark t={t} />
      <EndCard t={t} />
      <Captions t={t} />
    </AbsoluteFill>
  );
};
