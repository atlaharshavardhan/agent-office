import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig, interpolate, delayRender, continueRender } from "remotion";

const W = 1080, H = 1920;
const CY = "#50dcff", GREY = "rgba(150,158,170,0.9)";
// scene starts in base.mp4 (seconds)
const S = { s1: 0, s2: 5.792, s3a: 14.5, s3b: 19.0, s4: 22.667, s5: 31.042, s6: 36.042, end: 42.2, out: 45 };
const ease = (t: number) => { const x = Math.max(0, Math.min(1, t)); return x * x * (3 - 2 * x); };
const ramp = (t: number, a: number, d: number) => ease((t - a) / d);

// ---------- fonts
const fontHandle = typeof window !== "undefined" ? delayRender("fonts") : 0;
if (typeof window !== "undefined") {
  const fs = [["Inter", "Inter-Bold.otf", "700"], ["Inter", "Inter-SemiBold.otf", "600"], ["Inter", "Inter-Medium.otf", "500"]];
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
const Captions: React.FC<{ t: number }> = ({ t }) => {
  let i = -1; for (let k = 0; k < CHUNKS.length; k++) if (t >= CHUNKS[k].t0 - 0.12) i = k;
  if (i < 0) return null;
  const c = CHUNKS[i]; const next = CHUNKS[i + 1];
  const tEnd = next && next.t0 - c.t1 < 0.6 ? next.t0 - 0.12 : c.t1 + 0.35;
  if (t >= tEnd) return null;
  const op = Math.min(ramp(t, c.t0 - 0.12, 0.12), 1 - ramp(t, tEnd - 0.1, 0.1));
  const y = 250 + 10 * (1 - ramp(t, c.t0 - 0.12, 0.2));
  return (
    <div style={{ position: "absolute", top: y, left: 70, width: W - 140, textAlign: "center", opacity: op }}>
      <div style={{ fontFamily: "Inter", fontWeight: 700, fontSize: 56, lineHeight: 1.18, letterSpacing: -0.5, textShadow: "0 2px 18px rgba(0,0,0,0.6)" }}>
        {c.words.map((w, k) => {
          const on = t >= w.t0;
          const col = w.key ? (on ? CY : "rgba(80,220,255,0.45)") : on ? "#ffffff" : "rgba(160,168,180,0.55)";
          return <span key={k} style={{ color: col }}>{w.w + (k < c.words.length - 1 ? " " : "")}</span>;
        })}
      </div>
      <div style={{ marginTop: 16, fontFamily: "Inter", fontWeight: 500, fontSize: 17, letterSpacing: 2.5, color: "rgba(150,158,170,0.7)" }}>ILLUSTRATIVE · NOT TO SCALE</div>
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
      <div style={{ position: "absolute", top: q[1] - 40, left: right ? q[0] + 4 : undefined, right: right ? undefined : W - q[0] - 4,
        fontFamily: "Inter", fontWeight: 600, fontSize: 21, letterSpacing: 1.5, color: "#eef3f8", padding: "5px 11px",
        background: "rgba(8,12,18,0.72)", border: "1px solid rgba(255,255,255,0.22)", borderRadius: 8, opacity: ramp(op, 0.6, 0.4), whiteSpace: "nowrap" }}>{label}</div>
    </div>
  );
};
const Callouts: React.FC<{ t: number }> = ({ t }) => {
  const out: React.ReactNode[] = [];
  // S3a: camera points
  if (t >= S.s3a && t < S.s3b) {
    const u = t - S.s3a, z = 1 + 0.35 * ease(u / 4.5), hide = 1 - ramp(u, 3.9, 0.3);
    const P = (x: number, y: number) => mapZoom(x, y, z, 540, 1190);
    out.push(<Callout key="c1" p={P(606, 1001)} dx={120} dy={-150} label="FRONT · UP TO 250 M" op={ramp(u, 1.0, 0.5) * hide} />);
    out.push(<Callout key="c2" p={P(430, 1167)} dx={-130} dy={-90} label="B-PILLAR CAM" op={ramp(u, 1.6, 0.5) * hide} />);
    out.push(<Callout key="c3" p={P(540, 1406)} dx={150} dy={120} label="REAR CAM" op={ramp(u, 2.2, 0.5) * hide} />);
  }
  // S3b: in-car screen
  if (t >= S.s3b && t < S.s4) {
    const u = t - S.s3b, z = 1 + 0.85 * ease(u / 3.667), hw = 212 * z, hh = 128 * z;
    out.push(<Callout key="c4" p={[540 + hw * 0.55, 950 - hh]} dx={-30} dy={-120} label="REALITY VIEW · LIVE" op={ramp(u, 0.6, 0.5) * (1 - ramp(u, 2.9, 0.3))} dot={false} />);
  }
  // S4: detected objects
  if (t >= S.s4 && t < S.s5) {
    const u = t - S.s4, z = 1.15 - 0.15 * ease(u / 8.375), hide = 1 - ramp(u, 7.7, 0.4);
    const P = (x: number, y: number) => mapZoom(x, y, z, 540, 1000);
    out.push(<Callout key="o1" p={P(380, 640)} dx={-120} dy={-110} label="CAR · 18 M" op={ramp(u, 1.2, 0.5) * hide} />);
    out.push(<Callout key="o2" p={P(705, 1480)} dx={110} dy={-130} label="CAR · BEHIND" op={ramp(u, 1.9, 0.5) * hide} />);
    out.push(<Callout key="o3" p={P(298, 930)} dx={-60} dy={-120} label="PERSON" op={ramp(u, 3.5, 0.5) * hide} />);
    out.push(<Callout key="o4" p={P(790, 560)} dx={-150} dy={-30} label="PERSON · CROSSING?" op={ramp(u, 4.0, 0.5) * hide} />);
  }
  // S5: planned turn
  if (t >= S.s5 && t < S.s6) {
    const u = t - S.s5, z = 1 + 0.08 * ease(u / 5);
    out.push(<Callout key="p1" p={mapZoom(760, 335, z, 540, 900)} dx={-40} dy={150} label="RIGHT TURN · 40 M" op={ramp(u, 2.4, 0.5) * (1 - ramp(u, 4.6, 0.3))} />);
  }
  return <>{out}</>;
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
const OBJ_T = [1.0, 1.6, 2.2, 2.8, 3.3, 3.8, 4.3];
const hudState = (t: number): [string, string, string] => {
  if (t < S.s2) return ["38", "KM/H", "LIVE"];
  if (t < S.s3a) return ["38", "KM/H", "VIRTUAL VIEW"];
  if (t < S.s3b) return [String(Math.round(8 * ramp(t - S.s3a, 0.5, 0.8))), "CAMERAS", "360° COVERAGE"];
  if (t < S.s4) return ["8→1", "VIEWS", "BUILT BY AI"];
  if (t < S.s5) return [String(OBJ_T.filter((x) => t - S.s4 >= x).length), "OBJECTS", "TRACKED"];
  if (t < S.s6) return [String(Math.round(60 - 20 * ramp(t - S.s5, 0.4, 4))), "M", "RIGHT TURN AHEAD"];
  return ["38", "KM/H", "AI VIEW"];
};
const Hud: React.FC<{ t: number }> = ({ t }) => {
  const [num, unit, tag] = hudState(t);
  const op = ramp(t, 0.4, 0.5) * (1 - ramp(t, S.end - 0.3, 0.4));
  const y = 1560, y2 = y + 90, x0 = 60, x1 = W - 60;
  const scroll = (t * 60) % 22;
  const ticks = []; for (let i = 0; i < 48; i++) { const x = x0 + i * 22 - scroll; if (x < x0 || x > x1) continue; const big = (i % 6) === 0; ticks.push(<line key={i} x1={x} x2={x} y1={y2 - (big ? 17 : 7)} y2={y2 + (big ? 17 : 7)} stroke={big ? CY : "rgba(90,200,140,0.8)"} strokeWidth={big ? 4 : 3} />); }
  const amp = t >= S.s4 && t < S.s6 ? 16 : 7;
  const pts = Array.from({ length: 121 }, (_, i) => { const x = x0 + (i * (x1 - x0)) / 120; const yy = y2 + 92 - amp * Math.sin(i / 4 + t * 3) * Math.exp(-(((i - 60) / 45) ** 2)); return `${x},${yy}`; }).join(" ");
  const head = x0 + ((t % 6) / 6) * (x1 - x0);
  return (
    <div style={{ position: "absolute", inset: 0, opacity: op }}>
      <div style={{ position: "absolute", left: x0, top: y - 40, fontFamily: "Inter", display: "flex", alignItems: "baseline", gap: 12 }}>
        <span style={{ fontWeight: 700, fontSize: 66, color: "white" }}>{num}</span>
        <span style={{ fontWeight: 600, fontSize: 22, color: GREY, letterSpacing: 1.5 }}>{unit}</span>
        <span style={{ fontWeight: 600, fontSize: 22, color: CY, letterSpacing: 1.5, marginLeft: 14 }}>{tag}</span>
      </div>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <line x1={x0} x2={x1} y1={y2} y2={y2} stroke="rgba(255,255,255,0.25)" strokeWidth={2} />
        {ticks}
        <circle cx={head} cy={y2} r={6} fill="white" />
        <line x1={x0} x2={x1} y1={y2 + 92} y2={y2 + 92} stroke="rgba(255,255,255,0.15)" strokeWidth={2} />
        <polyline points={pts} fill="none" stroke="rgba(255,255,255,0.6)" strokeWidth={2} />
      </svg>
      <div style={{ position: "absolute", left: x0, top: y2 + 34, fontFamily: "Inter", fontWeight: 500, fontSize: 17, letterSpacing: 2.5, color: GREY }}>CAMERA FEEDS</div>
      <div style={{ position: "absolute", left: x0, top: y2 + 108, fontFamily: "Inter", fontWeight: 500, fontSize: 17, letterSpacing: 2.5, color: GREY }}>SPACE MAP</div>
    </div>
  );
};

const Watermark: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ position: "absolute", left: W - 58, top: 1060, transform: "rotate(-90deg)", transformOrigin: "0 0", opacity: 0.75 * (1 - ramp(t, S.end - 0.3, 0.3)), display: "flex", alignItems: "center", gap: 10, fontFamily: "Inter", fontWeight: 600, fontSize: 22, color: "white", whiteSpace: "nowrap" }}>
    <div style={{ width: 28, height: 28, borderRadius: 14, border: "3px solid white" }} />@TheInvisiTech
  </div>
);

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const u = t - S.end; if (u < 0) return null;
  const a = ramp(u, 0, 0.6), b = ramp(u, 0.35, 0.6), c = ramp(u, 0.9, 0.5);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: "rgba(4,6,10,0.8)", opacity: a }} />
      <div style={{ position: "absolute", left: 340, top: 470 + 30 * (1 - a), width: 400, height: 540, borderRadius: 36, overflow: "hidden", opacity: a, background: "#12161c", boxShadow: "0 30px 80px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.08)" }}>
        <img src={staticFile("car_card.png")} style={{ width: 400, height: 540, objectFit: "cover", transform: `scale(${1.12 - 0.12 * ease(u / 2.8)})` }} />
      </div>
      <div style={{ position: "absolute", top: 1070 + 20 * (1 - b), width: W, textAlign: "center", fontFamily: "Inter", fontWeight: 700, fontSize: 78, lineHeight: 1.12, opacity: b, letterSpacing: -0.5 }}>
        <div style={{ color: "white" }}>THE CAMERA THAT</div><div style={{ color: CY }}>DOESN'T EXIST.</div>
      </div>
      <div style={{ position: "absolute", top: 1300, width: W, textAlign: "center", opacity: c, fontFamily: "Inter" }}>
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

export const TeslaWhoop: React.FC<{ base?: string; aiChip?: boolean }> = ({ base = "base.mp4", aiChip = false }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const seg = PUSH.find((p) => t >= p[0] && t < p[1]) || PUSH[PUSH.length - 1];
  const sc = interpolate(t, [seg[0], seg[1]], [seg[2], seg[3]], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const ty = t >= S.s5 && t < S.s6 ? 280 * ease((t - S.s5) / 1.4) : t >= S.s6 ? 280 * (1 - ease((t - S.s6) / 1.8)) : 0;
  const flash = Math.max(1 - Math.abs(t - S.s2) / 0.35, 0) ;
  return (
    <AbsoluteFill style={{ background: "#05070a" }}>
      <AbsoluteFill style={{ transform: `translateY(${ty}px) scale(${sc})`, transformOrigin: `540px ${seg[4]}px` }}>
        <AbsoluteFill style={{ filter: `brightness(${base === "base_hf.mp4" && t < S.s3a ? 1.08 : 0.84}) contrast(1.12) saturate(1.05)` }}>
          <OffthreadVideo src={staticFile(base)} muted />
        </AbsoluteFill>
        <Callouts t={t} />
      </AbsoluteFill>
      {/* grade: vignette + top/bottom shades for type */}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 62% 55% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%)" }} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(3,5,8,0.92) 0px, rgba(3,5,8,0.65) 330px, rgba(3,5,8,0) 620px, rgba(3,5,8,0) 1380px, rgba(3,5,8,0.7) 1560px, rgba(3,5,8,0.92) 1920px)" }} />
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 55%, rgba(170,235,255,${0.75 * flash}) 0%, rgba(80,220,255,${0.35 * flash}) 45%, rgba(0,0,0,0) 80%)` }} />
      <VirtualCam t={t} />
      {aiChip && <AiChip t={t} />}
      <Hud t={t} />
      <Watermark t={t} />
      <EndCard t={t} />
      <Captions t={t} />
    </AbsoluteFill>
  );
};
