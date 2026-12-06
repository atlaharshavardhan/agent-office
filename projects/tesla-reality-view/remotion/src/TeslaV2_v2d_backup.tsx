import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig, interpolate, delayRender, continueRender } from "remotion";
import tracksV2 from "./tracks_v2.json";

const W = 1080, H = 1920;
const CY = "#50dcff", GREY = "rgba(150,158,170,0.9)";
// scene starts in base.mp4 (seconds)
const S = { s1: 0, s2: 5.792, s3a: 14.5, s3b: 19.0, s4: 22.667, s5: 31.042, s6: 36.042, end: 42.2, out: 45 };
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
  [0.2, 5.7, ["What if your Tesla could see the entire world around it...", "from a camera that [doesn't] [even] [exist?]"]],
  [6.1, 14.4, ["Well, that's the fascinating idea", "behind Tesla's [AI-powered] [vision] [system.]", "It doesn't need an actual camera", "[floating] [above] the car."]],
  [14.8, 22.6, ["[Cameras] around the vehicle", "capture the surroundings.", "[AI] processes those images", "to understand what's happening on the road."]],
  [23.0, 31.0, ["It builds an understanding", "of the [space] around the car...", "identifying [objects,] their positions,", "and how the environment is [changing.]"]],
  [31.3, 36.0, ["And using that understanding,", "the system can [plan] where the car should move next."]],
  [36.3, 44.9, ["So what looks like a camera view from the sky...", "is really [AI] [interpreting] the world around the car.", "The future of driving is getting [interesting.]"]],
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
    <div style={{ position: "absolute", top: y, left: 110, width: 800, textAlign: "center", opacity: op }}>
      <div style={{ fontFamily: "Poppins", fontWeight: 600, fontSize: 64, lineHeight: 1.22, letterSpacing: -0.5, textShadow: "0 3px 22px rgba(0,0,0,0.75)" }}>
        {c.words.map((w, k) => {
          const on = k === act;
          const col = on ? "#ffffff" : w.key && k < act ? "rgba(80,220,255,0.62)" : "rgba(150,156,166,0.72)";
          const sp = k < c.words.length - 1 ? " " : "";
          if (!on) return <span key={k} style={{ color: col }}>{w.w + sp}</span>;
          const HB = "#5b8cf0";
          return (
            <React.Fragment key={k}>
              <span style={{ position: "relative", display: "inline-block", color: col, fontWeight: 700, padding: "0 12px", margin: "0 -6px",
                background: "rgba(14,22,40,0.9)", border: `2.5px solid ${HB}`, lineHeight: 1.12 }}>
                {w.w}
                <span style={{ position: "absolute", left: -10, top: -10, width: 18, height: 18, borderRadius: 9, background: HB, boxShadow: "0 0 0 2px rgba(10,16,28,0.9)" }} />
                <span style={{ position: "absolute", right: -10, bottom: -10, width: 18, height: 18, borderRadius: 9, background: HB, boxShadow: "0 0 0 2px rgba(10,16,28,0.9)" }} />
              </span>{sp}
            </React.Fragment>
          );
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
const Callouts: React.FC<{ t: number }> = ({ t }) => {
  const out: React.ReactNode[] = [];
  // S3b: in-car screen
  if (t >= S.s3b && t < S.s4) {
    const u = t - S.s3b, z = 1 + 0.85 * ease(u / 3.667), hw = 212 * z, hh = 128 * z;
    out.push(<Callout key="c4" p={[540 + hw * 0.55, 950 - hh]} dx={-30} dy={-120} label="REALITY VIEW · LIVE" op={ramp(u, 0.6, 0.5) * (1 - ramp(u, 2.9, 0.3))} dot={false} />);
  }
  // S4: tracked boxes on the real cars and people in the shot
  if (t >= S.s4 && t < S.s5) {
    const u = t - S.s4, hide = 1 - ramp(u, 7.9, 0.3);
    const tb = TR.B;
    const focus = 1 - 0.55 * ramp(u, 4.0, 0.4); // others dim once the crossing person is locked
    out.push(<TrackBox key="b1" tr={tb.carR} u={u} label="CAR" op={ramp(u, 0.6, 0.4) * hide * focus} />);
    out.push(<TrackBox key="b2" tr={tb.carL} u={u} label="CAR" op={ramp(u, 1.2, 0.4) * (1 - ramp(u, 3.6, 0.3)) * hide} />);
    out.push(<TrackBox key="b3" tr={tb.pW} u={u} label="PERSON" small op={ramp(u, 1.9, 0.4) * hide * focus} />);
    out.push(<TrackBox key="b4" tr={tb.pX} u={u} label="PERSON · CROSSING" hero op={ramp(u, 4.0, 0.35) * hide} />);
  }
  // S5: planned route from the real car's position into the right turn
  if (t >= S.s5 && t < S.s6) {
    const u = t - S.s5;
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
  const [x0, y0, x1, y1] = boxAt(tr, u); const pad = hero ? 10 : 6;
  const L = Math.min(34, (x1 - x0) / 3), col = CY, sw = hero ? 5 : 3;
  const X0 = x0 - pad, Y0 = y0 - pad, X1 = x1 + pad, Y1 = y1 + pad;
  const corners = [[X0, Y0, 1, 1], [X1, Y0, -1, 1], [X0, Y1, 1, -1], [X1, Y1, -1, -1]];
  const fs = hero ? 34 : small ? 22 : 26;
  const labelLeft = Math.max(20, Math.min(X0, W - 20 - label.length * fs * 0.68));
  return (
    <div style={{ position: "absolute", inset: 0, opacity: op }}>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <rect x={X0} y={Y0} width={X1 - X0} height={Y1 - Y0} fill={hero ? "rgba(80,220,255,0.10)" : "rgba(80,220,255,0.04)"} stroke={col} strokeOpacity={0.35} strokeWidth={1.5} />
        {corners.map(([cx, cy, dx, dy], i) => <polyline key={i} points={`${cx},${cy + dy * L} ${cx},${cy} ${cx + dx * L},${cy}`} fill="none" stroke={col} strokeWidth={sw} />)}
      </svg>
      <div style={{ position: "absolute", left: labelLeft, top: Math.max(575, Y0 - fs - (hero ? 34 : 22)), fontFamily: "Inter", fontWeight: 700, fontSize: fs, letterSpacing: 1.2,
        color: hero ? "#031018" : "#eef3f8", background: hero ? CY : "rgba(8,12,18,0.75)", padding: hero ? "8px 16px" : "4px 10px", borderRadius: 8, whiteSpace: "nowrap",
        border: hero ? "none" : "1px solid rgba(80,220,255,0.5)" }}>{label}</div>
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
  { g: "front", a: 0.9, b: 1.85, title: "FRONT", sub: "3 CAMERAS · UP TO 250 M" },
  { g: "right", a: 1.85, b: 2.65, title: "RIGHT SIDE", sub: "2 CAMERAS · BLIND SPOT" },
  { g: "left", a: 2.65, b: 3.45, title: "LEFT SIDE", sub: "2 CAMERAS · BLIND SPOT" },
  { g: "rear", a: 3.45, b: 4.15, title: "REAR", sub: "1 CAMERA · BEHIND" },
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
  const z = 1 + 0.22 * ease(u / 4.5);
  const focus = (g: Cam["g"]) => { const G = GROUPS.find((x) => x.g === g)!; return ramp(u, G.a, 0.25) * (1 - ramp(u, G.b, 0.25)); };
  const anyFocus = ramp(u, 0.9, 0.3);
  const sweepA = 360 * ease((u - 1.0) / 3.0) - 90; // one smooth revolution
  const sweepOp = ramp(u, 1.0, 0.3) * (1 - ramp(u, 3.8, 0.3));
  const scanR = 120 + 900 * ease((u - 0.5) / 1.6), ringOp = (1 - ramp(u, 1.6, 0.6)) * ramp(u, 0.45, 0.1);
  const flash = ramp(u, 4.15, 0.3);
  const grp = GROUPS.find((G) => u >= G.a - 0.05 && u < G.b + 0.2);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: `${CAR_C[0]}px ${CAR_C[1]}px` }}>
        <Img src={staticFile("plate_real.png")} style={{ width: W, height: H, filter: "brightness(0.9) contrast(1.1)" }} />
        {/* ground dot grid, lit only inside the scan */}
        <AbsoluteFill style={{ backgroundImage: "radial-gradient(rgba(120,225,255,0.55) 1.3px, transparent 1.6px)", backgroundSize: "36px 36px", backgroundPosition: "18px 22px",
          WebkitMaskImage: `radial-gradient(circle at ${CAR_C[0]}px ${CAR_C[1]}px, rgba(0,0,0,0.75) 0px, rgba(0,0,0,0.25) ${Math.max(10, scanR * 0.55)}px, transparent ${scanR}px)`, opacity: 0.55 * ramp(u, 0.5, 0.4) * (1 - flash) }} />
        <svg width={W} height={H} style={{ position: "absolute", mixBlendMode: "screen" }}>
          <defs>
            {CAMS.map((c) => (
              <radialGradient key={c.id} id={`cg_${c.id}`} gradientUnits="userSpaceOnUse" cx={c.x} cy={c.y} r={c.len}>
                <stop offset="0" stopColor={CY} stopOpacity={0.55} /><stop offset="0.55" stopColor={CY} stopOpacity={0.16} /><stop offset="1" stopColor={CY} stopOpacity={0} />
              </radialGradient>
            ))}
            <radialGradient id="sweepFade" gradientUnits="userSpaceOnUse" cx={CAR_C[0]} cy={CAR_C[1]} r={760}>
              <stop offset="0.12" stopColor={CY} stopOpacity={0.0} /><stop offset="0.2" stopColor={CY} stopOpacity={0.5} /><stop offset="1" stopColor={CY} stopOpacity={0} />
            </radialGradient>
          </defs>
          {/* field-of-view cones */}
          {CAMS.map((c, i) => {
            const grow = ease((u - 0.7 - i * 0.05) / 0.8); if (grow <= 0) return null;
            const f = focus(c.g), dim = 1 - 0.72 * anyFocus * (1 - f);
            return (
              <g key={c.id} opacity={dim * (1 - flash)}>
                <path d={conePath(c, grow)} fill={`url(#cg_${c.id})`} />
                {f > 0.01 && <path d={conePath(c, grow)} fill={`url(#cg_${c.id})`} opacity={(c.g === "rear" ? 1.8 : 0.9) * f * (0.85 + 0.15 * Math.sin(u * 9))} />}
                {f > 0.01 && c.g === "rear" && <path d={conePath(c, grow)} fill={`url(#cg_${c.id})`} opacity={0.8 * f} />}
                <path d={conePath(c, grow)} fill="none" stroke={CY} strokeOpacity={0.25 + 0.5 * f} strokeWidth={1.5 + 0.8 * f} strokeDasharray="2 7" />
              </g>
            );
          })}
          {/* scan pulse ring */}
          {ringOp > 0 && <circle cx={CAR_C[0]} cy={CAR_C[1]} r={scanR} fill="none" stroke={CY} strokeOpacity={0.6 * ringOp} strokeWidth={3} />}
          {/* camera badges, with a hairline to the real mount point */}
          {CAMS.map((c, i) => {
            const pop = ramp(u, 0.2 + i * 0.09, 0.35); const f = focus(c.g);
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

// ---------- the "virtual camera" marker in scene 2
const VirtualCam: React.FC<{ t: number }> = ({ t }) => {
  const op = ramp(t, 11.6, 0.4) * (1 - ramp(t, 14.2, 0.3));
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
  if (t < S.s3b) return [String([0,1,2,3,4,5,6,7].filter((i) => t - S.s3a >= 0.37 + i * 0.09).length), "CAMERAS", "360° COVERAGE"];
  if (t < S.s4) return ["8→1", "VIEWS", "BUILT BY AI"];
  if (t < S.s5) return [String(OBJ_T.filter((x) => t - S.s4 >= x).length), "OBJECTS", "TRACKED"];
  if (t < S.s6) return [String(Math.round(60 - 20 * ramp(t - S.s5, 0.4, 4))), "M", "RIGHT TURN AHEAD"];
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
        <span style={{ fontWeight: 700, fontSize: 54, color: "white", textShadow: "0 2px 14px rgba(0,0,0,0.6)" }}>{num}</span>
        <span style={{ fontWeight: 600, fontSize: 20, color: GREY, letterSpacing: 1.5 }}>{unit}</span>
        <span style={{ fontWeight: 600, fontSize: 20, color: CY, letterSpacing: 1.5, marginLeft: 10 }}>{tag}</span>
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
  <div style={{ position: "absolute", right: 70, top: 200, opacity: 0.8 * ramp(t, TITLE_END - 0.1, 0.4) * (1 - ramp(t, S.end - 0.3, 0.3)), display: "flex", alignItems: "center", gap: 10, fontFamily: "Inter", fontWeight: 600, fontSize: 24, color: "white", whiteSpace: "nowrap", textShadow: "0 2px 10px rgba(0,0,0,0.6)" }}>
    <div style={{ width: 26, height: 26, borderRadius: 13, border: "3px solid white" }} />@TheInvisiTech
  </div>
);

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const u = t - S.end; if (u < 0) return null;
  const a = ramp(u, 0, 0.6), b = ramp(u, 0.35, 0.6), c = ramp(u, 0.9, 0.5);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: "rgba(4,6,10,0.8)", opacity: a }} />
      <div style={{ position: "absolute", left: 350, top: 330 + 30 * (1 - a), width: 380, height: 510, borderRadius: 36, overflow: "hidden", opacity: a, background: "#12161c", boxShadow: "0 30px 80px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.08)" }}>
        <img src={staticFile("car_card.png")} style={{ width: 380, height: 510, objectFit: "cover", transform: `scale(${1.12 - 0.12 * ease(u / 2.8)})` }} />
      </div>
      <div style={{ position: "absolute", top: 900 + 20 * (1 - b), width: W, textAlign: "center", fontFamily: "Inter", fontWeight: 700, fontSize: 78, lineHeight: 1.12, opacity: b, letterSpacing: -0.5 }}>
        <div style={{ color: "white" }}>THE CAMERA THAT</div><div style={{ color: CY }}>DOESN'T EXIST.</div>
      </div>
      <div style={{ position: "absolute", top: 1120, width: W, textAlign: "center", opacity: c, fontFamily: "Inter" }}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 14 }}>
          <div style={{ width: 40, height: 40, borderRadius: 20, border: "3px solid white" }} />
          <span style={{ fontWeight: 700, fontSize: 42, color: "white" }}>InvisiTech</span>
        </div>
        <div style={{ marginTop: 8, fontWeight: 500, fontSize: 27, color: GREY }}>Tech Behind Everyday Life</div>
        <div style={{ margin: "34px auto 0", width: 280, height: 72, borderRadius: 36, background: "#e62828", color: "white", fontWeight: 700, fontSize: 31, lineHeight: "72px", transform: `scale(${1 + 0.04 * Math.sin(u * 5) * ramp(u, 1.4, 0.3)})` }}>Subscribe</div>
      </div>
    </AbsoluteFill>
  );
};

// per-scene extra camera push (WHOOP: every shot moves)
const PUSH: [number, number, number, number, number][] = [ // start, end, from, to, originY
  [S.s1, S.s2, 1.0, 1.06, 1150], [S.s2, S.s3a, 1.0, 1.04, 1000], [S.s3a, S.s3b, 1.0, 1.03, 1190],
  [S.s3b, S.s4, 1.0, 1.02, 950], [S.s4, S.s5, 1.0, 1.05, 1000], [S.s5, S.s6, 1.0, 1.04, 700], [S.s6, S.out, 1.04, 1.0, 1000],
];

const AiChip: React.FC<{ t: number }> = ({ t }) => {
  const on = (a: number, b: number) => Math.min(ramp(t, a, 0.4), 1 - ramp(t, b - 0.3, 0.3));
  const op = Math.max(on(8.6, 14.5), on(22.9, 42.2));
  if (op <= 0.001) return null;
  const label = t < 14.5 ? "AI VISUALIZATION · NOT A REAL CAMERA" : "AI VISUALIZATION";
  return (
    <div style={{ position: "absolute", top: 512, width: W, textAlign: "center", opacity: op }}>
      <span style={{ display: "inline-flex", alignItems: "center", gap: 10, fontFamily: "Inter", fontWeight: 600, fontSize: 20, letterSpacing: 2, color: CY,
        padding: "7px 14px", borderRadius: 20, background: "rgba(6,12,18,0.7)", border: "1px solid rgba(80,220,255,0.45)" }}>
        <span style={{ width: 8, height: 8, borderRadius: 4, background: CY, opacity: 0.6 + 0.4 * Math.sin(t * 5) }} />{label}
      </span>
    </div>
  );
};

export const TeslaV2: React.FC<{ base?: string; aiChip?: boolean }> = ({ base = "base_v2.mp4", aiChip = true }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const seg = PUSH.find((p) => t >= p[0] && t < p[1]) || PUSH[PUSH.length - 1];
  const sc = interpolate(t, [seg[0], seg[1]], [seg[2], seg[3]], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const ty = t >= S.s5 - 0.4 && t < S.s6 + 0.4 ? -250 * ramp(t, S.s5 - 0.4, 0.5) * (1 - ramp(t, S.s6, 0.4)) : 0;
  const flash = Math.max(1 - Math.abs(t - S.s2) / 0.35, 0) ;
  return (
    <AbsoluteFill style={{ background: "#05070a" }}>
      <AbsoluteFill style={{ transform: `translateY(${ty}px) scale(${sc})`, transformOrigin: `540px ${seg[4]}px` }}>
        <AbsoluteFill style={{ filter: `brightness(${t < S.s3a ? 1.08 : t >= S.s4 && t < S.s6 ? 1.0 : 0.84}) contrast(1.12) saturate(1.05)` }}>
          <OffthreadVideo src={staticFile(base)} muted />
        </AbsoluteFill>
        {t >= S.s3a && t < S.s3b && <CamScene u={t - S.s3a} />}
        <Callouts t={t} />
      </AbsoluteFill>
      {/* grade: vignette + top/bottom shades for type */}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 62% 55% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%)" }} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(3,5,8,0.92) 0px, rgba(3,5,8,0.65) 330px, rgba(3,5,8,0) 620px, rgba(3,5,8,0) 1120px, rgba(3,5,8,0.62) 1300px, rgba(3,5,8,0.78) 1480px, rgba(3,5,8,0.92) 1920px)" }} />
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 55%, rgba(170,235,255,${0.75 * flash}) 0%, rgba(80,220,255,${0.35 * flash}) 45%, rgba(0,0,0,0) 80%)` }} />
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
