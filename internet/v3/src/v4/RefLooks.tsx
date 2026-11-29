import React, { useLayoutEffect, useMemo } from 'react';
import { AbsoluteFill, staticFile, useCurrentFrame } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree, useLoader } from '@react-three/fiber';
import { RoundedBox } from '@react-three/drei';
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing';
import * as THREE from 'three';
import { hash } from '../lib/anim';
import { MAIN as MAIN_M, HYD, LONDON, WEB, LL } from '../tail/Globe';
import { winTex } from './Packets';
import { stripeTex } from './Fiber';

/* 29 Nov: Harsh's "15 Nov style" looks, as STILLS first (no video): 1 gold ones-and-zeros wall with a 3D lock, 2 chunky numbered tiles from a low camera,
   3 tiles printed with 8 glowing digits, 4 real blue Earth with the cable web and the 99% line, 5 real night shore with the cable going into the sea. */
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const FONT = 'Manrope, "Helvetica Neue", Arial, sans-serif', MONO = '"IBM Plex Mono", "DejaVu Sans Mono", monospace';
const mk = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')!] as const; };
const tx = (c: HTMLCanvasElement) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
const usePhoto = () => { const p = useLoader(THREE.TextureLoader, staticFile('dog-real.jpg')); return p.image as HTMLImageElement; };
const Cam: React.FC<{ p: number[]; l: number[]; fov: number; roll?: number }> = ({ p, l, fov, roll = 0 }) => { const { camera } = useThree(); useLayoutEffect(() => { const c = camera as THREE.PerspectiveCamera; c.position.set(p[0], p[1], p[2]); c.fov = fov; c.near = 0.05; c.far = 900; c.up.set(0, 1, 0); c.lookAt(l[0], l[1], l[2]); c.rotateZ(roll); c.updateProjectionMatrix(); }); return null; };
const Fx: React.FC<{ b?: number; th?: number }> = ({ b = 0.7, th = 0.6 }) => <EffectComposer><Bloom intensity={b} luminanceThreshold={th} luminanceSmoothing={0.25} mipmapBlur /><Vignette eskil={false} offset={0.22} darkness={0.78} /></EffectComposer>;
const Shell: React.FC<{ bg: string; children: React.ReactNode; over?: React.ReactNode }> = ({ bg, children, over }) => <AbsoluteFill style={{ background: bg }}><ThreeCanvas width={1080} height={1920} gl={{ antialias: true }} camera={{ fov: 40 }}><color attach="background" args={[bg]} />{children}</ThreeCanvas>{over}</AbsoluteFill>;

/* ---------- 1. the photo as a wall of gold ones and zeros, a 3D lock in front ---------- */
const SYM = '@#$%&*?<>/~+=!^';
/* t = seconds. 0 to 0.7 s the photo turns into digits (top to bottom), the digits keep flickering; from 2.0 s a gold lock drops in and snaps shut at 2.7 s (encryption) */
const WallTex: React.FC<{ t: number }> = ({ t }) => { const img = usePhoto(); const C = 46, Rw = 82, cs = 46;
  const d = useMemo(() => { const [s0, sg] = mk(C, Rw); sg.fillStyle = '#1a1208'; sg.fillRect(0, 0, C, Rw); sg.filter = 'contrast(1.45) saturate(1.3)'; sg.drawImage(img, 0, 12, C, C * img.height / img.width); sg.filter = 'none'; return sg.getImageData(0, 0, C, Rw).data; }, [img]);
  const [cv0, tex] = useMemo(() => { const [c] = mk(C * cs, Rw * cs); return [c, tx(c)] as const; }, []);
  const g = cv0.getContext('2d')!; g.fillStyle = '#050308'; g.fillRect(0, 0, cv0.width, cv0.height); g.textAlign = 'center'; g.textBaseline = 'middle';
  for (let y = 0; y < Rw; y++) for (let x = 0; x < C; x++) { const i = (y * C + x) * 4, lum = (d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11) / 255, L = Math.pow(Math.max(0, Math.min(1, (lum - 0.1) / 0.75)), 1.2), hc = hash(x * 13.1 + y * 7.7);
    if ((y / Rw) * 0.75 + hc * 0.25 > t / 0.7) { g.fillStyle = `rgb(${d[i]},${d[i + 1]},${d[i + 2]})`; g.fillRect(x * cs, y * cs, cs, cs); continue; }
    const scr = Math.max(0, Math.min(1, (t - 2.74 - hc * 0.5) / 0.25)), h = hash(x * 3.7 + y * 9.1 + Math.floor(t * 7 + hc * 7) * 1.37);
    if (scr > 0) { const v = 0.25 + 0.75 * hash(x * 5.3 + y * 2.9 + Math.floor(t * 5 + hc * 5)); g.fillStyle = `rgb(${Math.round(70 + 30 * hc)},${Math.round(44 + 18 * hc)},${Math.round(14 + 8 * hc)})`; g.fillRect(x * cs, y * cs, cs, cs); g.fillStyle = `rgb(${Math.round(255 * v)},${Math.round(196 * v)},${Math.round(70 * v)})`; g.font = `700 ${Math.round(cs * 0.82)}px ${MONO}`; g.fillText(SYM[Math.floor(h * SYM.length) % SYM.length], x * cs + cs / 2, y * cs + cs / 2 + 2); continue; }
    const K = 0.8 + 1.0 * L, r = Math.min(255, Math.round((d[i] * 0.85 + 255 * 0.15 * lum) * K)), gg = Math.min(255, Math.round((d[i + 1] * 0.85 + 190 * 0.15 * lum) * K)), b = Math.min(255, Math.round(d[i + 2] * 0.75 * K));
    g.fillStyle = `rgb(${Math.round(d[i] * 0.6)},${Math.round(d[i + 1] * 0.5)},${Math.round(d[i + 2] * 0.38)})`; g.fillRect(x * cs, y * cs, cs, cs); g.fillStyle = `rgb(${r},${gg},${b})`; g.font = `${L > 0.5 ? 800 : 600} ${Math.round(cs * (0.78 + 0.3 * L))}px ${MONO}`; g.fillText(h > 0.5 ? '1' : '0', x * cs + cs / 2, y * cs + cs / 2 + 2); }
  tex.needsUpdate = true;
  return <mesh><planeGeometry args={[8.6, 15.33]} /><meshBasicMaterial map={tex} toneMapped={false} /></mesh>; };
const Lock: React.FC<{ t: number }> = ({ t }) => { const gold = { color: '#e9a92c', metalness: 0.95, roughness: 0.22, emissive: '#5a3200', emissiveIntensity: 0.55 }, steel = { color: '#d9dde6', metalness: 1, roughness: 0.16, emissive: '#20242c', emissiveIntensity: 0.5 };
  const sh = useMemo(() => { const pts: THREE.Vector3[] = []; for (let k = 0; k <= 6; k++) pts.push(V(-0.5, 0.1 + k * 0.1, 0)); for (let k = 1; k < 24; k++) { const a = Math.PI - (k / 24) * Math.PI; pts.push(V(Math.cos(a) * 0.5, 0.7 + Math.sin(a) * 0.5, 0)); } for (let k = 6; k >= 0; k--) pts.push(V(0.5, 0.1 + k * 0.1, 0)); return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 90, 0.13, 20, false); }, []);
  const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); }, inn = sm((t - 2.0) / 0.35), shut = sm((t - 2.62) / 0.08), pop = Math.max(0, 1 - Math.abs(t - 2.74) / 0.22);
  const away = sm((t - 3.85) / 0.4); if (inn <= 0.001 || away >= 0.999) return null;
  return <group position={[0.45 + away * 1.6, -1.6 + (1 - inn) * 5.5 - away * 7.5, 2.4]} rotation={[0.06, -0.42 + (1 - inn) * 1.2, 0.04]} scale={1.5 * (0.6 + 0.4 * inn) * (1 + 0.06 * pop)}>
    <mesh geometry={sh} position={[0, 0.42 + 0.3 * (1 - shut), 0]}><meshStandardMaterial {...steel} /></mesh>
    <RoundedBox args={[1.7, 1.36, 0.6]} radius={0.16} smoothness={6} position={[0, -0.1, 0]}><meshStandardMaterial {...gold} emissiveIntensity={0.55 + 1.6 * pop} /></RoundedBox>
    <RoundedBox args={[1.46, 1.12, 0.06]} radius={0.1} smoothness={4} position={[0, -0.1, 0.3]}><meshStandardMaterial color="#f6c452" metalness={0.9} roughness={0.3} emissive="#6a3c00" emissiveIntensity={0.5 + 1.6 * pop} /></RoundedBox>
    <mesh position={[0, 0.02, 0.345]}><circleGeometry args={[0.15, 28]} /><meshBasicMaterial color="#1a0d02" /></mesh><mesh position={[0, -0.2, 0.345]}><planeGeometry args={[0.12, 0.36]} /><meshBasicMaterial color="#1a0d02" /></mesh>
    <pointLight position={[0, 0.2, 1.6]} intensity={5 + 30 * pop} color="#ffd9a0" distance={6} /></group>; };
/* 4.0 to 6.4 s, same gold wall (Harsh 29 Nov: the blue lens shot did not match): a gold magnifying glass comes in over the scrambled wall, an eye looks, blinks, and finds NOTHING TO SEE */
const Lens: React.FC<{ t: number }> = ({ t }) => { const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); }, inn = sm((t - 4.0) / 0.45); if (inn <= 0) return null;
  const cx = 540 + (1 - inn) * 760 + 16 * Math.sin(t * 1.7), cy = 860 + 14 * Math.cos(t * 1.3), r = 270, bl = Math.max(0, 1 - Math.abs(t - 5.05) / 0.12), card = sm((t - 5.35) / 0.3), look = Math.sin(t * 5) * 26 * (1 - card);
  return <AbsoluteFill><svg width={1080} height={1920}><defs><clipPath id="lzC"><circle cx={cx} cy={cy} r={r - 10} /></clipPath><linearGradient id="lzR" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff0b8" /><stop offset="0.45" stopColor="#e9a92c" /><stop offset="1" stopColor="#8a5a12" /></linearGradient><radialGradient id="lzG" cx="0.35" cy="0.3"><stop offset="0" stopColor="#3a2608" stopOpacity={0.82} /><stop offset="1" stopColor="#0c0703" stopOpacity={0.93} /></radialGradient></defs>
    <g style={{ filter: 'drop-shadow(0 18px 30px rgba(0,0,0,.6))' }}>
      <g transform={`translate(${cx} ${cy}) rotate(42)`}><rect x={r - 4} y={-26} width={250} height={52} rx={24} fill="url(#lzR)" /><rect x={r + 40} y={-26} width={170} height={52} rx={24} fill="#3a2046" /></g>
      <circle cx={cx} cy={cy} r={r} fill="url(#lzG)" stroke="url(#lzR)" strokeWidth={20} /></g>
    <g clipPath="url(#lzC)">{Array.from({ length: 49 }).map((_, k) => { const gx = k % 7, gy = Math.floor(k / 7), h = hash(k * 7.3 + Math.floor(t * 4 + hash(k) * 4)); return <text key={k} x={cx - 240 + gx * 80} y={cy - 220 + gy * 80} fontFamily={MONO} fontWeight={800} fontSize={58} textAnchor="middle" fill={k % 3 ? '#ffc94a' : '#fff0c0'} opacity={0.5 + 0.5 * hash(k + 3)}>{SYM[Math.floor(h * SYM.length) % SYM.length]}</text>; })}
      <path d={`M ${cx - 150} ${cy - 150} A 210 210 0 0 1 ${cx - 30} ${cy - 205}`} stroke="#fff" strokeOpacity={0.35} strokeWidth={10} fill="none" strokeLinecap="round" /></g>
    <g opacity={1 - card} transform={`translate(${cx} ${cy})`}><path d={`M -150 0 Q 0 ${-92 * (1 - bl)} 150 0 Q 0 ${92 * (1 - bl)} -150 0 Z`} fill="#fff8ea" stroke="#2a1806" strokeWidth={6} />
      {bl < 0.6 && <g><circle cx={look} cy={0} r={48} fill="#b4701c" /><circle cx={look} cy={0} r={24} fill="#1a0d02" /><circle cx={look - 14} cy={-14} r={9} fill="#fff" /></g>}</g>
    <g opacity={card} transform={`translate(${cx} ${cy}) scale(${0.85 + 0.15 * card})`}><rect x={-218} y={-50} width={436} height={100} rx={22} fill="#1e0f2a" stroke="#ffc94a" strokeWidth={6} /><text x={0} y={2} textAnchor="middle" dominantBaseline="central" fontFamily={FONT} fontWeight={900} fontSize={40} textLength={356} lengthAdjust="spacingAndGlyphs" fill="#ffe2a0">NOTHING TO SEE</text></g>
  </svg></AbsoluteFill>; };
export const BINWALL_FRAMES = 192;
export const RefBinWall: React.FC = () => { const t = useCurrentFrame() / 30, u = Math.min(1, t / 6.4), k = u * u * (3 - 2 * u);
  return <Shell bg="#050308" over={<Lens t={t} />}><Cam p={[-1.5 + 1.1 * k, -0.4 + 0.2 * k, 12.6 - 1.2 * k]} l={[0.05, -0.1 - 0.5 * k, 0]} fov={62} roll={0.01 * (1 - k)} /><ambientLight intensity={0.5} /><directionalLight position={[-4, 6, 8]} intensity={3.2} color="#fff0d0" /><directionalLight position={[6, -2, 5]} intensity={1.6} color="#ffb040" /><directionalLight position={[0, 8, -2]} intensity={2} color="#9ab8ff" />
    <WallTex t={t} /><Lock t={t} /><Fx b={0.55} th={0.72} /></Shell>; };

/* ---------- tiles cut from the photo (thick boxes; the front face shows its piece of the atlas) ---------- */
type Place = (ix: number, iy: number, i: number) => { p: number[]; r: number[] };
const Tiles: React.FC<{ cols: number; rows: number; s: number; depth: number; gap: number; draw: (g: CanvasRenderingContext2D, img: HTMLImageElement, W: number, H: number, e: CanvasRenderingContext2D) => void; place: Place; side: string; glow?: number }> = ({ cols, rows, s, depth, gap, draw, place, side, glow = 0 }) => { const img = usePhoto();
  const [map, emi] = useMemo(() => { const W = cols * 256, H = rows * 256, [c, g] = mk(W, H), [c2, e] = mk(W, H); e.fillStyle = '#000'; e.fillRect(0, 0, W, H); draw(g, img, W, H, e); return [tx(c), tx(c2)]; }, [img]);
  const sideM = useMemo(() => new THREE.MeshStandardMaterial({ color: side, roughness: 0.38, metalness: 0.55 }), []), front = useMemo(() => new THREE.MeshStandardMaterial({ map, roughness: 0.42, metalness: 0.08, emissive: '#ffffff', emissiveMap: glow ? emi : map, emissiveIntensity: glow || 0.16 }), [map]);
  const geos = useMemo(() => Array.from({ length: cols * rows }, (_, i) => { const ix = i % cols, iy = Math.floor(i / cols), g = new THREE.BoxGeometry(s - gap, s - gap, depth), uv = g.attributes.uv; for (let k = 16; k < 20; k++) uv.setXY(k, (ix + uv.getX(k)) / cols, (rows - 1 - iy + uv.getY(k)) / rows); return g; }), []);
  return <>{geos.map((g, i) => { const ix = i % cols, iy = Math.floor(i / cols), q = place(ix, iy, i); return <mesh key={i} geometry={g} position={q.p as any} rotation={q.r as any} material={[sideM, sideM, sideM, sideM, front, sideM]} />; })}</>; };
const cover = (g: CanvasRenderingContext2D, img: HTMLImageElement, W: number, H: number) => { const ih = Math.min(img.height, img.width * H / W), iw = ih * W / H; g.drawImage(img, (img.width - iw) / 2, (img.height - ih) * 0.3, iw, ih, 0, 0, W, H); };

/* ---------- 2. chunky numbered tiles breaking away, camera low ---------- */
export const RefChunky: React.FC = () => { const cols = 8, rows = 10, s = 0.78;
  const place: Place = (ix, iy, i) => { const x0 = (ix - (cols - 1) / 2) * s, y0 = ((rows - 1) / 2 - iy) * s + 4.3, h1 = hash(i * 3.1 + 1), h2 = hash(i * 5.7 + 2), h3 = hash(i * 9.3 + 4), d = (ix + (rows - iy) * 1.25) / (cols + rows * 1.25), u = Math.max(0, Math.min(1, (d - 0.42 + (h1 - 0.5) * 0.3) / 0.5)), e = u * u;
    return { p: [x0 + (h2 - 0.3) * 3.4 * e + e * 1.2, y0 + (h3 - 0.25) * 3.2 * e + e * 1.4, e * (1.2 + h1 * 6.5)], r: [(h1 - 0.5) * 3.2 * e, (h2 - 0.5) * 3.6 * e, (h3 - 0.5) * 2.4 * e] }; };
  const draw = (g: CanvasRenderingContext2D, img: HTMLImageElement, W: number, H: number) => { cover(g, img, W, H); for (let i = 0; i < cols * rows; i++) { const x = (i % cols) * 256, y = Math.floor(i / cols) * 256; g.fillStyle = 'rgba(20,9,30,.88)'; g.beginPath(); g.roundRect(x + 14, y + 14, 132, 50, 12); g.fill(); g.fillStyle = '#ffc24a'; g.font = `800 34px ${MONO}`; g.textBaseline = 'middle'; g.fillText('#' + String(i * 25 + 4).padStart(4, '0'), x + 24, y + 41); g.strokeStyle = 'rgba(255,220,150,.5)'; g.lineWidth = 5; g.strokeRect(x + 3, y + 3, 250, 250); } };
  return <Shell bg="#05061a"><fog attach="fog" args={['#05061a', 14, 40]} /><Cam p={[-3.3, 0.75, 8.4]} l={[0.7, 4.9, 0.6]} fov={58} roll={-0.05} />
    <ambientLight intensity={0.75} /><directionalLight position={[-4, 6, 9]} intensity={2.6} color="#fff1dc" /><directionalLight position={[7, 3, 2]} intensity={1.4} color="#ffb454" /><pointLight position={[1, 5, 3]} intensity={30} color="#ffb454" distance={12} />
    <mesh rotation-x={-Math.PI / 2} position={[0, 0.38, 0]}><planeGeometry args={[80, 80]} /><meshStandardMaterial color="#0a0c2a" roughness={0.25} metalness={0.7} /></mesh>
    <Tiles cols={cols} rows={rows} s={s} depth={0.34} gap={0.035} draw={draw} place={place} side="#b9781c" /><Fx b={0.35} th={0.85} /></Shell>; };

/* ---------- 3. each tile is 8 glowing digits ---------- */
export const RefBinTiles: React.FC = () => { const cols = 5, rows = 7, s = 1.0;
  const place: Place = (ix, iy, i) => { const h1 = hash(i * 2.3 + 7), h2 = hash(i * 4.1 + 3), h3 = hash(i * 6.7 + 5); return { p: [(ix - (cols - 1) / 2) * s * 1.1, ((rows - 1) / 2 - iy) * s * 1.1, (h1 - 0.5) * 0.9], r: [(h2 - 0.5) * 0.22, (h3 - 0.5) * 0.28, (h1 - 0.5) * 0.05] }; };
  const draw = (g: CanvasRenderingContext2D, img: HTMLImageElement, W: number, H: number, e: CanvasRenderingContext2D) => { cover(g, img, W, H); g.fillStyle = 'rgba(8,5,20,.66)'; g.fillRect(0, 0, W, H);
    for (let i = 0; i < cols * rows; i++) { const x = (i % cols) * 256, y = Math.floor(i / cols) * 256; g.strokeStyle = '#c98a22'; g.lineWidth = 8; g.strokeRect(x + 6, y + 6, 244, 244); [g, e].forEach((c, q) => { c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = `800 78px ${MONO}`; for (let k = 0; k < 8; k++) { const one = hash(i * 8.3 + k * 1.7) > 0.5; c.fillStyle = q ? (one ? '#ffcf70' : '#a8641a') : (one ? '#ffe7ae' : '#f2a93a'); c.fillText(one ? '1' : '0', x + 44 + (k % 4) * 56, y + 92 + Math.floor(k / 4) * 84); } }); } };
  return <Shell bg="#04040f" over={<AbsoluteFill style={{ fontFamily: FONT }}><div style={{ position: 'absolute', top: 190, left: 0, right: 0, textAlign: 'center', fontSize: 46, fontWeight: 800, color: '#f4ead2', textShadow: '0 2px 14px #000' }}>every piece is just <span style={{ color: '#ffc24a' }}>8 digits</span></div></AbsoluteFill>}>
    <Cam p={[4.2, -2.6, 11.6]} l={[0, 0.75, 0]} fov={50} roll={0.03} /><ambientLight intensity={0.55} /><directionalLight position={[-5, 5, 8]} intensity={2.2} color="#fff0d8" /><directionalLight position={[6, -2, 4]} intensity={1.2} color="#7f96ff" />
    <Tiles cols={cols} rows={rows} s={s} depth={0.3} gap={0.02} draw={draw} place={place} side="#8a5a12" glow={1.5} /><Fx b={0.9} th={0.55} /></Shell>; };

/* ---------- 4. the real blue Earth, the cable web, our yellow route, 99% ---------- */
const R = 10, ll = (p: LL, r = R) => { const la = (p[1] * Math.PI) / 180, lo = (p[0] * Math.PI) / 180; return V(r * Math.cos(la) * Math.cos(lo), r * Math.sin(la), -r * Math.cos(la) * Math.sin(lo)); };
const PORTS: LL[] = [[72.85, 19], [80.3, 13.1], [103.8, 1.3], [114.2, 22.3], [121.5, 31.2], [139.8, 35.5], [55.3, 25.3], [43.1, 11.6], [32.5, 29.9], [29.9, 31.2], [5.4, 43.3], [-9.1, 38.7], [-4.5, 50.8], [-74, 40.5], [-80.2, 25.8], [-43.2, -22.9], [18.4, -33.9], [39.7, -4], [3.4, 6.4], [-17.4, 14.7], [151.2, -33.9], [115.9, -32], [106.8, -6.1], [79.9, 6.9], [67, 24.8], [12.5, 41.5], [23.7, 37.9], [35.5, 33.9], [-122.4, 37.8], [-157.9, 21.3], [144.8, 13.5], [100.3, 5.4], [-6.3, 53.3], [10, 53.6], [-21.9, 64.1], [-38.5, -3.7]];
const Earth: React.FC = () => { const sat = useLoader(THREE.TextureLoader, staticFile('earth-bm.jpg'));
  const map = useMemo(() => { const [c, g] = mk(4096, 2048); g.filter = 'saturate(0.55) brightness(0.72) contrast(1.25)'; g.drawImage(sat.image as any, 0, 0, 4096, 2048); g.filter = 'none'; g.globalCompositeOperation = 'multiply'; g.fillStyle = '#5f8dff'; g.fillRect(0, 0, 4096, 2048); g.globalCompositeOperation = 'screen'; g.fillStyle = '#081a4a'; g.fillRect(0, 0, 4096, 2048); return tx(c); }, [sat]);
  const arcs = useMemo(() => { const out: THREE.BufferGeometry[] = []; const arc = (a: LL, b: LL, lift: number) => { const A = ll(a).normalize(), B = ll(b).normalize(), ang = A.angleTo(B), pts: THREE.Vector3[] = []; for (let k = 0; k <= 48; k++) { const u = k / 48, p = A.clone().multiplyScalar(Math.sin((1 - u) * ang)).add(B.clone().multiplyScalar(Math.sin(u * ang))).normalize(); pts.push(p.multiplyScalar(R * (1.004 + lift * ang * Math.sin(Math.PI * u)))); } out.push(new THREE.BufferGeometry().setFromPoints(pts)); };
    for (let i = 0; i < PORTS.length; i++) for (let j = i + 1; j < PORTS.length; j++) { const h = hash(i * 37.3 + j * 11.9); if (h > 0.87) arc(PORTS[i], PORTS[j], 0.025 + hash(i + j * 3.3) * 0.04); }
    WEB.forEach((w) => out.push(new THREE.BufferGeometry().setFromPoints(w.map((p) => ll(p, R * 1.004))))); return out; }, []);
  const route = useMemo(() => new THREE.CatmullRomCurve3([HYD, ...MAIN_M, LONDON].map((p) => ll(p, R * 1.008))), []), tube = useMemo(() => new THREE.TubeGeometry(route, 500, 0.045, 8), []), glow = useMemo(() => new THREE.TubeGeometry(route, 300, 0.13, 8), []);
  const lineM = useMemo(() => new THREE.LineBasicMaterial({ color: '#eaf3ff', transparent: true, opacity: 0.6 }), []);
  return <group rotation={[0, 0, 0]}>
    <mesh><sphereGeometry args={[R, 128, 96]} /><meshStandardMaterial map={map} emissiveMap={map} emissive="#ffffff" emissiveIntensity={0.55} roughness={0.75} metalness={0.05} /></mesh>
    {arcs.map((g, i) => <primitive key={i} object={new THREE.Line(g, lineM)} />)}
    <mesh geometry={glow}><meshBasicMaterial color="#ffb21a" transparent opacity={0.28} blending={THREE.AdditiveBlending} depthWrite={false} /></mesh><mesh geometry={tube}><meshBasicMaterial color="#ffd23a" toneMapped={false} /></mesh>
    {[HYD, LONDON].map((p, i) => <mesh key={i} position={ll(p, R * 1.012)}><sphereGeometry args={[0.13, 16, 16]} /><meshBasicMaterial color="#fff2c0" toneMapped={false} /></mesh>)}
    {PORTS.map((p, i) => <mesh key={'p' + i} position={ll(p, R * 1.004)}><sphereGeometry args={[0.035, 8, 8]} /><meshBasicMaterial color="#ffffff" /></mesh>)}</group>; };
export const RefEarth: React.FC = () => { const c = ll([36, 26], 1).multiplyScalar(45), cam = (() => { const k = new THREE.PerspectiveCamera(44, 1080 / 1920, 0.05, 900); k.position.set(c.x, c.y, c.z); k.lookAt(0, 4.2, 0); k.updateMatrixWorld(); return k; })(), sx = (p: LL) => { const v = ll(p, R * 1.012).project(cam); return [540 + v.x * 540, 960 - v.y * 960]; }, stars = useMemo(() => { const a = new Float32Array(900 * 3); for (let i = 0; i < 900; i++) { const v = V(hash(i) - 0.5, hash(i + 0.31) - 0.5, hash(i + 0.77) - 0.5).normalize().multiplyScalar(300); a.set([v.x, v.y, v.z], i * 3); } return a; }, []);
  return <Shell bg="#02030c" over={<AbsoluteFill style={{ fontFamily: FONT, textAlign: 'center' }}>
    <div style={{ position: 'absolute', top: 150, left: 0, right: 0, fontSize: 210, fontWeight: 900, color: '#ffd23a', letterSpacing: -4, textShadow: '0 0 50px rgba(255,190,40,.55), 0 6px 0 #5a3a00' }}>99%</div>
    <div style={{ position: 'absolute', top: 400, left: 0, right: 0, fontSize: 50, fontWeight: 800, color: '#f2f5ff', textShadow: '0 2px 16px #000' }}>of data between continents</div>
    <div style={{ position: 'absolute', top: 470, left: 0, right: 0, fontSize: 36, fontWeight: 600, color: '#9fc2ff' }}>travels through cables under the sea</div>
    {[['London', LONDON, -210, -78], ['Hyderabad', HYD, -110, 34]].map(([n, p, dx, dy]: any) => <div key={n} style={{ position: 'absolute', left: sx(p)[0] + dx, top: sx(p)[1] + dy, padding: '8px 20px', borderRadius: 30, background: 'rgba(6,10,30,.86)', border: '2px solid rgba(255,210,58,.8)', color: '#fff', fontSize: 34, fontWeight: 800 }}>{n}</div>)}</AbsoluteFill>}>
    <Cam p={[c.x, c.y, c.z]} l={[0, 4.2, 0]} fov={44} /><ambientLight intensity={0.5} /><directionalLight position={[c.x * 0.4 + 30, 30, c.z * 0.6]} intensity={2.4} color="#dfeaff" />
    <points><bufferGeometry><bufferAttribute attach="attributes-position" args={[stars, 3]} /></bufferGeometry><pointsMaterial color="#cfe0ff" size={1.3} sizeAttenuation={false} /></points>
    <Earth /><Fx b={0.5} th={0.8} /></Shell>; };

/* ---------- 5. the real night shore: wet sand, still water with the city in it, the armoured cable going in ---------- */
const armourTex = () => { const [c, g] = mk(256, 256); g.fillStyle = '#23262e'; g.fillRect(0, 0, 256, 256); for (let i = -16; i < 32; i++) { const y = i * 16; const gr = g.createLinearGradient(0, y, 0, y + 16); gr.addColorStop(0, '#0d0f14'); gr.addColorStop(0.45, '#aeb6c6'); gr.addColorStop(1, '#16181e'); g.strokeStyle = gr; g.lineWidth = 13; g.beginPath(); g.moveTo(-10, y); g.lineTo(266, y + 96); g.stroke(); } const t = tx(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(26, 1); return t; };
const City: React.FC<{ flip?: boolean }> = ({ flip }) => { const tex = useMemo(() => [0, 1, 2, 3, 4, 5].map(winTex), []);
  return <group position={[0, 0, -170]} scale={[1, flip ? -1.9 : 1, 1]}>
    {Array.from({ length: 78 }).map((_, i) => { const x = -230 + i * 6 + hash(i) * 4, c = Math.exp(-Math.pow((x + 20) / 70, 2)) + 0.5 * Math.exp(-Math.pow((x - 120) / 35, 2)), w = 4.5 + hash(i + 3) * 5, h = 5 + (hash(i + 5) ** 1.6) * 62 * c + 6 * c, m = tex[i % 6].clone(); m.repeat.set(Math.max(1, Math.round(w / 4)), Math.max(1, Math.round(h / 8))); m.wrapS = m.wrapT = THREE.RepeatWrapping; m.needsUpdate = true;
      return <mesh key={i} position={[x, h / 2, -hash(i + 9) * 30]}><boxGeometry args={[w, h, w]} /><meshBasicMaterial map={m} color={flip ? '#b4aec4' : '#ffffff'} transparent={!!flip} opacity={flip ? 0.85 : 1} /></mesh>; })}
    {/* the sea link bridge */}
    <mesh position={[-140, 3, 30]}><boxGeometry args={[150, 0.5, 2]} /><meshBasicMaterial color={flip ? '#5a4a30' : '#ffcf8a'} /></mesh>
    {[-165, -120].map((x) => <group key={x} position={[x, 0, 30]}><mesh position={[0, 13, 0]}><boxGeometry args={[1.2, 26, 1.2]} /><meshBasicMaterial color="#cfd6ff" transparent opacity={flip ? 0.4 : 1} /></mesh>{Array.from({ length: 9 }).map((_, k) => [-1, 1].map((sd) => <mesh key={k + '' + sd} position={[sd * (k + 1) * 1.6, 14 - k * 1.25 + 1, 0]} rotation-z={sd * -0.92}><boxGeometry args={[0.12, (k + 1) * 3.9, 0.12]} /><meshBasicMaterial color="#aeb8ff" transparent opacity={flip ? 0.25 : 0.8} /></mesh>))}</group>)}</group>; };
export const SHORENEW_FRAMES = 150;
export const RefShore: React.FC = () => { const t = useCurrentFrame() / 30, ck = (() => { const u = Math.min(1, t / 5); return u * u * (3 - 2 * u); })(); const sandY = (z: number) => (z > -6 ? 0.02 + (z + 6) * 0.085 : Math.max(-7, (z + 6) * 0.2 - Math.pow(Math.max(0, -6 - z), 1.5) * 0.03))   /* the sea bed drops away quickly: the wire visibly goes DOWN into the water (Harsh 29 Nov) */, cx = (z: number) => -0.2 - (z + 6.5) * 0.085 + 0.5 * Math.sin(z * 0.2);
  const path = useMemo(() => new THREE.CatmullRomCurve3(Array.from({ length: 50 }).map((_, i) => { const z = 24 - i * 1.1; return V(cx(z), sandY(z) + 0.3, z); })), []), cable = useMemo(() => new THREE.TubeGeometry(path, 500, 0.33, 22), []), arm = useMemo(() => { const x = stripeTex('#3b4078', '#c9cdf2', 22, 1); x.repeat.set(8, 1); return x; }, []), armB = useMemo(() => { const x = stripeTex('#000000', '#ffffff', 22, 1); x.repeat.set(8, 1); x.colorSpace = THREE.NoColorSpace; return x; }, []);   /* 29 Nov: the wire design of the old shore shot (striped steel strands + the jointed pipe through the surf) */
  const sand = useMemo(() => { const g = new THREE.PlaneGeometry(160, 90, 160, 90); g.rotateX(-Math.PI / 2); g.translate(0, 0, 5); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, sandY(z) + 0.05 * Math.sin(x * 0.9 + z * 0.4) + 0.035 * Math.sin(x * 2.3 - z * 1.7) - 0.16 * Math.exp(-Math.pow((x - cx(z)) / 0.9, 2))); } g.computeVertexNormals(); return g; }, []);
  const rip = useMemo(() => { const [c, g] = mk(512, 512); g.fillStyle = '#808080'; g.fillRect(0, 0, 512, 512); for (let i = 0; i < 900; i++) { const y = hash(i) * 512, x = hash(i + 0.5) * 512, w = 20 + hash(i + 0.2) * 110, v = 60 + Math.floor(hash(i + 0.9) * 150); g.fillStyle = `rgba(${v},${v},${v},.5)`; g.fillRect(x, y, w, 1.5 + hash(i + 0.4) * 2.5); g.fillRect(x - 512, y, w, 2); } const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(10, 46); return t; }, []);
  const stars = useMemo(() => { const a = new Float32Array(500 * 3); for (let i = 0; i < 500; i++) a.set([(hash(i) - 0.5) * 700, 40 + hash(i + 0.3) * 260, -330], i * 3); return a; }, []);
  rip.offset.set(t * 0.004, t * 0.03);
  const glowT = useMemo(() => { const [c, g] = mk(128, 128); const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,240,200,1)'); gr.addColorStop(0.2, 'rgba(255,190,90,.7)'); gr.addColorStop(0.55, 'rgba(255,150,40,.16)'); gr.addColorStop(1, 'rgba(255,140,30,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return tx(c); }, []);   /* the same warm, luminous light as the old shore shot (Harsh 29 Nov) */
  return <Shell bg="#060a1e">
    <fog attach="fog" args={['#0a1030', 90, 420]} /><Cam p={[-3.6 - 0.6 * ck, 6.6 + 0.6 * ck, 20 - 13 * ck]} l={[0.6 + 0.2 * ck, -5.5 - 2.5 * ck, -30]} fov={64} />   {/* higher and tilted down, so the SEA is clearly seen and the wire is seen going under it (Harsh 29 Nov) */}
    <ambientLight intensity={0.5} color="#8fa4ff" /><directionalLight position={[-40, 60, -120]} intensity={1.3} color="#cfd8ff" /><directionalLight position={[10, 9, 24]} intensity={2.2} color="#ffd9b0" />
    {/* sky glow behind the city, moon, stars */}
    <mesh position={[0, 40, -340]}><planeGeometry args={[900, 260]} /><shaderMaterial vertexShader="varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }" fragmentShader="varying vec2 v; void main(){ float h = smoothstep(0.42, 0.0, v.y - 0.33); vec3 c = mix(vec3(.02,.03,.10), vec3(.42,.26,.34), h*h*.9) + vec3(.28,.14,.04)*pow(h,5.); gl_FragColor = vec4(c,1.); }" /></mesh>
    <points><bufferGeometry><bufferAttribute attach="attributes-position" args={[stars, 3]} /></bufferGeometry><pointsMaterial color="#dfe8ff" size={1.6} sizeAttenuation={false} fog={false} /></points>
    <mesh position={[70, 118, -330]}><circleGeometry args={[11, 48]} /><meshBasicMaterial color="#fff3d6" fog={false} toneMapped={false} /></mesh>
    <City /><City flip />
    <mesh position={[70, -118 * 0.9, -330]} scale={[1, 3.2, 1]}><circleGeometry args={[11, 48]} /><meshBasicMaterial color="#b8ad92" fog={false} transparent opacity={0.5} /></mesh>
    {/* the water: dark, glossy, a little see-through so the upside-down city shows as a reflection */}
    <mesh rotation-x={-Math.PI / 2} position={[0, 0, -175]}><planeGeometry args={[900, 360]} /><meshStandardMaterial color="#0c2f7a" emissive="#06184a" emissiveIntensity={0.7} roughness={0.2} metalness={0.7} bumpMap={rip} bumpScale={0.9} transparent opacity={0.6} /></mesh>
    {/* depth: a few more sheets of water lower down, so the deeper the wire goes the more it fades into the dark */}
    {[-0.35, -0.8, -1.4, -2.1, -3.0].map((y, q) => <mesh key={'dw' + q} rotation-x={-Math.PI / 2} position={[0, y, -175]}><planeGeometry args={[900, 360]} /><meshBasicMaterial color="#07184a" transparent opacity={0.4} depthWrite={false} /></mesh>)}
    {/* the water's edge: soft foam lines that breathe in and out, and the moon's glitter on the sea */}
    {Array.from({ length: 34 }).map((_, i) => <mesh key={'fm' + i} position={[-50 + i * 3, 0.05, -6.1 + 0.35 * Math.sin(i * 0.9 + t * 1.3)]} rotation-x={-Math.PI / 2}><planeGeometry args={[3.3, 0.22]} /><meshBasicMaterial color="#dfeaff" transparent opacity={0.5 + 0.2 * Math.sin(t * 2 + i)} /></mesh>)}
    {Array.from({ length: 22 }).map((_, i) => <mesh key={'gl' + i} position={[9 + i * 2.6 + Math.sin(t * 1.4 + i) * 0.6, 0.08, -16 - i * 7]} rotation-x={-Math.PI / 2}><planeGeometry args={[2.5 + hash(i) * 5, 0.3]} /><meshBasicMaterial color="#fff3d6" transparent opacity={(0.5 - i * 0.015) * (0.55 + 0.45 * Math.sin(t * 3 + i * 1.7))} /></mesh>)}
    <mesh geometry={sand}><meshStandardMaterial color="#6a6078" roughness={0.75} metalness={0.05} /></mesh>
    {Array.from({ length: 46 }).map((_, i) => { const x = (hash(i) - 0.5) * 44, z = 16 - hash(i + 7) * 24; if (Math.abs(x - cx(z)) < 1.2) return null; const s = 0.1 + hash(i + 3) ** 3 * 0.8; return <mesh key={i} position={[x, sandY(z) + s * 0.15, z]} scale={[s * 1.4, s * 0.6, s]} rotation={[hash(i + 9) * 3, hash(i + 11) * 3, 0]}><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color="#1c1a26" roughness={0.5} metalness={0.3} flatShading /></mesh>; })}
    <mesh geometry={cable}><meshStandardMaterial map={arm} bumpMap={armB} bumpScale={2} roughness={0.36} metalness={0.5} emissive="#1c2050" emissiveIntensity={0.35} /></mesh>
    {Array.from({ length: 22 }).map((_, i) => { const zz = -2.5 - i * 0.62, a = V(cx(zz), sandY(zz) + 0.3, zz), b = V(cx(zz - 0.3), sandY(zz - 0.3) + 0.3, zz - 0.3), c2 = V(cx(zz + 0.3), sandY(zz + 0.3) + 0.3, zz + 0.3), d = b.sub(c2).normalize(), q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d); return <mesh key={'jr' + i} position={a} quaternion={q}><cylinderGeometry args={[0.47, 0.53, 0.5, 18]} /><meshStandardMaterial color="#3a4196" roughness={0.5} metalness={0.3} emissive="#141a52" emissiveIntensity={0.4} /></mesh>; })}
    {/* where it enters the water: a warm glow that carries on under the surface */}
    {(() => { /* ONE light travelling down the cable into the sea (Harsh), a short fading trail behind it */ const e = Math.min(1, t / 4.7), w = 0.05 + 0.68 * (e * e * (3 - 2 * e)), out: React.ReactNode[] = [];
      for (let q = 0; q < 9; q++) { const ww = w - q * 0.012; if (ww < 0.005) break; const pt = path.getPointAt(Math.min(0.999, ww)), k = 1 - q / 9, under = pt.y < 0.25 ? Math.max(0.1, 1 + (pt.y - 0.3) * 0.45) : 1;
        out.push(<group key={'ol' + q} position={[pt.x, pt.y + 0.36, pt.z]}><mesh><sphereGeometry args={[q ? 0.16 * k + 0.04 : 0.3, 16, 16]} /><meshBasicMaterial color="#fff0c8" transparent opacity={(q ? 0.8 * k : 1) * under} toneMapped={false} /></mesh><sprite scale={q ? [2.0 * k + 0.5, 2.0 * k + 0.5, 1] : [6.4, 6.4, 1]}><spriteMaterial map={glowT} transparent opacity={(q ? 0.8 * k : 1) * under} depthWrite={false} blending={THREE.AdditiveBlending} /></sprite>{q === 0 && <pointLight color="#ffb454" intensity={165 * under} distance={42} decay={1.4} position={[0, 1.6, 0]} />}</group>); }
      return out; })()}
    <Fx b={0.8} th={0.62} /></Shell>; };
