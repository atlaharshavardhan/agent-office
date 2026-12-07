// iPhone Duo full clip (Remotion + three.js), open -> use -> close.
// 2D Figma hands (node 1:74) hold a real 3D phone: polished navy titanium body, glass,
// live inner screen (home -> Photos across both halves -> home), then both hands close it
// like a book and turn it right; the cover screen wakes on the lock screen.
import React, { useMemo, useState } from 'react';
import { AbsoluteFill, useCurrentFrame, interpolate, Easing, staticFile, delayRender, continueRender } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { P } from './duoParts';

export const MOVIE_FPS = 30;
export const MOVIE_FRAMES = 345;

// ---------- layout (pixels on the 1080x1920 canvas, same as the Figma art) ----------
const W = 1080, H = 1920, HINGE = 540;
const PH = { x: 119, y: 570, w: 842, h: 601 };
const HW = HINGE - PH.x;             // half width 421
const CY = PH.y + PH.h / 2;          // 870.5
const T = 28;                        // one half's thickness (~5.2 mm)
const BEZEL = 16;
const SCR = { w: 2 * (HW - BEZEL), h: PH.h - 2 * BEZEL };   // inner display 810 x 569
const TEX = 2;                                              // canvas pixels per screen pixel

// ---------- timeline ----------
const ease = Easing.bezier(0.65, 0, 0.35, 1);
const r = (f, a, b) => interpolate(f, [a, b], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease });
const lin = (f, a, b) => interpolate(f, [a, b], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
const TL = {
  wake: [16, 32], tapApp: 50, open: [56, 76], scroll: [80, 150], tapPhoto: 112, swapPhoto: [116, 128],
  home: [158, 178], fold: [190, 242], turn: [214, 262], coverWake: [256, 272], notif: [282, 298],
};

// ---------- small helpers ----------
const Svg = ({ html, style }) => (
  <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} fill="none"
    style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible', ...style }} dangerouslySetInnerHTML={{ __html: html }} />
);
const ARM_EXT_L = '<path d="M0 1698L-90 1960L0 1960Z" fill="#89543F"/>';
const ARM_EXT_R = '<path d="M1080 1708L1155 1960L1080 1960Z" fill="#AD7355"/>';

function roundShape(x0, y0, x1, y1, tl, tr, br, bl) {
  const s = new THREE.Shape();
  s.moveTo(x0 + bl, y0); s.lineTo(x1 - br, y0); s.quadraticCurveTo(x1, y0, x1, y0 + br);
  s.lineTo(x1, y1 - tr); s.quadraticCurveTo(x1, y1, x1 - tr, y1);
  s.lineTo(x0 + tl, y1); s.quadraticCurveTo(x0, y1, x0, y1 - tl);
  s.lineTo(x0, y0 + bl); s.quadraticCurveTo(x0, y0, x0 + bl, y0);
  return s;
}
function shapeGeo(shape, u0, uw, v0, vh) {
  const g = new THREE.ShapeGeometry(shape, 24), p = g.attributes.position, uv = [];
  for (let i = 0; i < p.count; i++) uv.push((p.getX(i) - u0) / uw, (p.getY(i) - v0) / vh);
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return g;
}
function canvasTex(w, h) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return [c, t];
}

// ---------- procedural photos (Indian holiday look: beaches, hills, sunsets) ----------
const PALETTES = [
  ['#ff9a5a', '#ffd27a', '#fff2c2', '#2f6f8f', '#174a63'], ['#5aa9e6', '#bfe3ff', '#fff6d5', '#3d8a5a', '#1f5a3a'],
  ['#3b2a6b', '#e2738c', '#ffd0a0', '#33264f', '#1c1533'], ['#7cc6fe', '#e6f6ff', '#ffffff', '#8a7f6a', '#5c5444'],
  ['#ff6f61', '#ffc3a0', '#fff1d6', '#2c6e7f', '#18414c'], ['#2d4a8a', '#8fb3ff', '#e9f0ff', '#4f7d4a', '#2c4a2a'],
  ['#f4a259', '#f7e1a0', '#fffbe8', '#5b8e7d', '#2f5249'], ['#6a4c93', '#f6a6b2', '#ffe3d3', '#3d3466', '#221d3d'],
];
function paintPhoto(ctx, x, y, w, h, seed) {
  const [s1, s2, sun, l1, l2] = PALETTES[seed % PALETTES.length];
  const g = ctx.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, s1); g.addColorStop(0.62, s2); g.addColorStop(1, s2);
  ctx.fillStyle = g; ctx.fillRect(x, y, w, h);
  const rnd = (k) => { const v = Math.sin(seed * 91.7 + k * 12.9) * 43758.5; return v - Math.floor(v); };
  ctx.fillStyle = sun; ctx.globalAlpha = 0.95; ctx.beginPath();
  ctx.arc(x + w * (0.25 + 0.5 * rnd(1)), y + h * (0.3 + 0.2 * rnd(2)), Math.min(w, h) * (0.08 + 0.06 * rnd(3)), 0, 7); ctx.fill(); ctx.globalAlpha = 1;
  for (const [col, base, amp] of [[l1, 0.62, 0.16], [l2, 0.74, 0.1]]) {
    ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(x, y + h);
    for (let i = 0; i <= 12; i++) ctx.lineTo(x + (w * i) / 12, y + h * (base - amp * Math.abs(Math.sin(i * (0.7 + rnd(4)) + seed))));
    ctx.lineTo(x + w, y + h); ctx.closePath(); ctx.fill();
  }
  if (seed % 2 === 0) { // sea shimmer
    ctx.fillStyle = 'rgba(255,255,255,.25)';
    for (let i = 0; i < 6; i++) ctx.fillRect(x + w * rnd(10 + i), y + h * (0.8 + 0.15 * rnd(20 + i)), w * 0.12, 2 * TEX);
  }
}

const UI = "'Plex Sans', Arial, sans-serif", DISPLAY = "'Sora', Arial, sans-serif";

// Photos app across both halves: library grid on the left, the picked photo big on the right.
function drawPhotos(ctx, f) {
  const S = TEX, cw = SCR.w * S, ch = SCR.h * S, half = cw / 2;
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, cw, ch);
  const scroll = 330 * S * r(f, TL.scroll[0], TL.scroll[1]);
  // left: grid
  ctx.save(); ctx.beginPath(); ctx.rect(0, 92 * S, half, ch); ctx.clip();
  const pad = 18 * S, gap = 4 * S, cols = 4, tile = (half - 2 * pad - gap * (cols - 1)) / cols;
  for (let i = 0; i < 40; i++) {
    const tx = pad + (i % cols) * (tile + gap), ty = 104 * S + Math.floor(i / cols) * (tile + gap) - scroll;
    if (ty > ch || ty + tile < 0) continue;
    ctx.save(); ctx.beginPath(); ctx.roundRect(tx, ty, tile, tile, 4 * S); ctx.clip(); paintPhoto(ctx, tx, ty, tile, tile, i + 3); ctx.restore();
  }
  ctx.restore();
  const grad = ctx.createLinearGradient(0, 0, 0, 110 * S); grad.addColorStop(0, '#000'); grad.addColorStop(0.75, 'rgba(0,0,0,.85)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = grad; ctx.fillRect(0, 0, half, 110 * S);
  ctx.fillStyle = '#fff'; ctx.font = `600 ${34 * S}px ${DISPLAY}`; ctx.fillText('Library', pad, 70 * S);
  ctx.fillStyle = '#4da3ff'; ctx.font = `500 ${15 * S}px ${UI}`; ctx.fillText('Select', half - pad - 50 * S, 66 * S);
  // segmented control
  const segY = ch - 56 * S; ctx.fillStyle = 'rgba(60,60,67,.75)'; ctx.beginPath(); ctx.roundRect(pad + 30 * S, segY, half - 2 * pad - 60 * S, 34 * S, 17 * S); ctx.fill();
  ['Years', 'Months', 'Days', 'All'].forEach((t, i, a) => {
    const sw = (half - 2 * pad - 60 * S) / a.length, sx = pad + 30 * S + i * sw;
    if (i === 3) { ctx.fillStyle = 'rgba(120,120,128,.9)'; ctx.beginPath(); ctx.roundRect(sx + 2 * S, segY + 2 * S, sw - 4 * S, 30 * S, 15 * S); ctx.fill(); }
    ctx.fillStyle = '#fff'; ctx.font = `500 ${13 * S}px ${UI}`; ctx.textAlign = 'center'; ctx.fillText(t, sx + sw / 2, segY + 22 * S); ctx.textAlign = 'left';
  });
  // right: the picked photo
  const x0 = half + 24 * S, w = half - 48 * S;
  ctx.fillStyle = '#fff'; ctx.font = `600 ${30 * S}px ${DISPLAY}`; ctx.fillText('Goa', x0, 66 * S);
  ctx.fillStyle = 'rgba(235,235,245,.6)'; ctx.font = `500 ${14 * S}px ${UI}`; ctx.fillText('Palolem Beach · 10 Dec 2025', x0, 92 * S);
  const swap = r(f, TL.swapPhoto[0], TL.swapPhoto[1]);
  const py = 112 * S, phh = ch - py - 70 * S;
  ctx.save(); ctx.beginPath(); ctx.roundRect(x0, py, w, phh, 14 * S); ctx.clip();
  paintPhoto(ctx, x0, py, w, phh, 0);
  if (swap > 0) { ctx.globalAlpha = swap; paintPhoto(ctx, x0, py, w, phh, 9); ctx.globalAlpha = 1; }
  ctx.restore();
  // toolbar
  ctx.fillStyle = '#4da3ff';
  [0.12, 0.37, 0.63, 0.88].forEach((p) => { ctx.beginPath(); ctx.arc(x0 + w * p, ch - 34 * S, 9 * S, 0, 7); ctx.fill(); });
}

// Lock screen on the 5.4" cover display.
function drawLock(ctx, cw, ch, f) {
  const S = TEX;
  const g = ctx.createLinearGradient(0, 0, 0, ch); g.addColorStop(0, '#120d2e'); g.addColorStop(0.55, '#3c2360'); g.addColorStop(1, '#c86f6a');
  ctx.fillStyle = g; ctx.fillRect(0, 0, cw, ch);
  ctx.fillStyle = 'rgba(255,255,255,.7)';
  for (let i = 0; i < 40; i++) { const a = Math.sin(i * 77.1) * 1e4; const b = Math.sin(i * 13.3) * 1e4; ctx.fillRect((a - Math.floor(a)) * cw, (b - Math.floor(b)) * ch * 0.45, 2 * S, 2 * S); }
  for (const [col, base] of [['#5a2d5e', 0.74], ['#2a1838', 0.86]]) {
    ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(0, ch);
    for (let i = 0; i <= 10; i++) ctx.lineTo((cw * i) / 10, ch * (base - 0.05 * Math.sin(i * 0.9 + base * 10)));
    ctx.lineTo(cw, ch); ctx.closePath(); ctx.fill();
  }
  ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(255,255,255,.9)';
  ctx.font = `500 ${17 * S}px ${UI}`; ctx.fillText('Tuesday 10 December', cw / 2, 92 * S);
  ctx.font = `600 ${96 * S}px ${DISPLAY}`; ctx.fillText('10:08', cw / 2, 190 * S);
  // notification
  const n = r(f, TL.notif[0], TL.notif[1]);
  if (n > 0) {
    ctx.globalAlpha = n; const ny = ch - 190 * S + 30 * S * (1 - n);
    ctx.fillStyle = 'rgba(245,245,250,.22)'; ctx.beginPath(); ctx.roundRect(14 * S, ny, cw - 28 * S, 74 * S, 20 * S); ctx.fill();
    ctx.fillStyle = '#34c759'; ctx.beginPath(); ctx.roundRect(26 * S, ny + 17 * S, 40 * S, 40 * S, 10 * S); ctx.fill();
    ctx.textAlign = 'left'; ctx.fillStyle = '#fff'; ctx.font = `600 ${15 * S}px ${UI}`; ctx.fillText('Amma', 78 * S, ny + 32 * S);
    ctx.fillStyle = 'rgba(255,255,255,.8)'; ctx.font = `500 ${14 * S}px ${UI}`; ctx.fillText('Dinner at 8? Bring curd', 78 * S, ny + 54 * S);
    ctx.fillStyle = 'rgba(255,255,255,.5)'; ctx.font = `500 ${12 * S}px ${UI}`; ctx.textAlign = 'right'; ctx.fillText('now', cw - 26 * S, ny + 32 * S);
    ctx.globalAlpha = 1;
  }
  ctx.textAlign = 'center';
  for (const x of [56 * S, cw - 56 * S]) { ctx.fillStyle = 'rgba(30,30,40,.55)'; ctx.beginPath(); ctx.arc(x, ch - 60 * S, 24 * S, 0, 7); ctx.fill(); }
  ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.fillRect(cw / 2 - 60 * S, ch - 16 * S, 120 * S, 5 * S);
  ctx.textAlign = 'left';
}

// ---------- three.js phone ----------
const Env = () => {
  const { gl, scene } = useThree();
  useMemo(() => { const pm = new THREE.PMREMGenerator(gl); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; }, [gl, scene]);
  return null;
};

const Phone = ({ f, homeImg }) => {
  const fold = 90 * r(f, TL.fold[0], TL.fold[1]);
  const turn = 90 * r(f, TL.turn[0], TL.turn[1]);
  const rad = THREE.MathUtils.degToRad;
  const zc = (HW / 2) * Math.sin(rad(fold));

  const res = useMemo(() => {
    const metal = new THREE.MeshPhysicalMaterial({ color: '#25395c', metalness: 1, roughness: 0.2, clearcoat: 0.5, clearcoatRoughness: 0.15 });
    const glass = new THREE.MeshPhysicalMaterial({ color: '#04060b', metalness: 0.1, roughness: 0.06, clearcoat: 1 });
    const body = (sign) => {
      const i = 3, x0 = sign < 0 ? -HW + i : i - 0.5, x1 = sign < 0 ? -i + 0.5 : HW - i, y0 = -PH.h / 2 + i, y1 = PH.h / 2 - i;
      const ro = 32, rh = 3;
      const s = sign < 0 ? roundShape(x0, y0, x1, y1, ro, rh, rh, ro) : roundShape(x0, y0, x1, y1, rh, ro, ro, rh);
      const g = new THREE.ExtrudeGeometry(s, { depth: T - 6, bevelEnabled: true, bevelThickness: 3, bevelSize: 3, bevelSegments: 5, curveSegments: 20 });
      return g;
    };
    const [innerC, innerT] = canvasTex(SCR.w * TEX, SCR.h * TEX);
    const [appC] = canvasTex(SCR.w * TEX, SCR.h * TEX);
    const CW = HW - 2 * 14, CH = PH.h - 2 * 14;
    const [coverC, coverT] = canvasTex(CW * TEX, CH * TEX);
    const [backC, backT] = canvasTex(HW * TEX, PH.h * TEX);
    // back of the camera half (outer edge is on the canvas LEFT)
    { const c = backC.getContext('2d'), S = TEX, w = backC.width, h = backC.height;
      const g = c.createLinearGradient(0, 0, w, h); g.addColorStop(0, '#2a4068'); g.addColorStop(0.5, '#192a4a'); g.addColorStop(1, '#101b33');
      c.fillStyle = g; c.fillRect(0, 0, w, h);
      c.fillStyle = '#0c1426'; c.strokeStyle = '#4a6288'; c.lineWidth = 2 * S; c.beginPath(); c.roundRect(24 * S, 24 * S, 196 * S, 74 * S, 37 * S); c.fill(); c.stroke();
      for (const cx of [62, 130]) { c.fillStyle = '#05070d'; c.beginPath(); c.arc(cx * S, 61 * S, 26 * S, 0, 7); c.fill(); c.strokeStyle = '#5b7399'; c.lineWidth = 3 * S; c.stroke();
        c.fillStyle = '#16264a'; c.beginPath(); c.arc(cx * S, 61 * S, 12 * S, 0, 7); c.fill(); }
      c.fillStyle = '#efe3c4'; c.beginPath(); c.arc(188 * S, 61 * S, 11 * S, 0, 7); c.fill(); backT.needsUpdate = true; }
    const half = (sign) => {
      const sx0 = sign < 0 ? -SCR.w / 2 : 1, sx1 = sign < 0 ? -1 : SCR.w / 2;
      const scr = sign < 0 ? roundShape(sx0, -SCR.h / 2, sx1, SCR.h / 2, 20, 0, 0, 20) : roundShape(sx0, -SCR.h / 2, sx1, SCR.h / 2, 0, 20, 20, 0);
      const outer = roundShape(-CW / 2, -CH / 2, CW / 2, CH / 2, sign < 0 ? 4 : 20, sign < 0 ? 20 : 4, sign < 0 ? 20 : 4, sign < 0 ? 4 : 20);
      return {
        body: body(sign),
        screen: shapeGeo(scr, -SCR.w / 2, SCR.w, -SCR.h / 2, SCR.h),
        outer: shapeGeo(outer, -CW / 2, CW, -CH / 2, CH),
      };
    };
    return {
      metal, glass, L: half(-1), R: half(1), innerC, innerT, appC, coverC, coverT, backT,
      innerMat: new THREE.MeshBasicMaterial({ map: innerT, toneMapped: false }),
      coverMat: new THREE.MeshBasicMaterial({ map: coverT, toneMapped: false }),
      backMat: new THREE.MeshPhysicalMaterial({ map: backT, roughness: 0.12, metalness: 0.2, clearcoat: 1 }),
    };
  }, []);

  // ----- draw the inner screen for this frame -----
  {
    const c = res.innerC.getContext('2d'), cw = res.innerC.width, ch = res.innerC.height;
    c.fillStyle = '#000'; c.fillRect(0, 0, cw, ch);
    if (homeImg) {
      const s = Math.max(cw / homeImg.width, ch / homeImg.height), iw = homeImg.width * s, ih = homeImg.height * s, ox = (cw - iw) / 2, oy = (ch - ih) / 2;
      const openP = r(f, TL.open[0], TL.open[1]) * (1 - r(f, TL.home[0], TL.home[1]));
      // home screen zooms back slightly while the app is open
      c.save(); const z = 1 + 0.06 * openP; c.translate(cw / 2, ch / 2); c.scale(z, z); c.translate(-cw / 2, -ch / 2);
      c.drawImage(homeImg, ox, oy, iw, ih); c.restore();
      if (openP > 0) {
        const icon = { x: 460 * s + ox, y: 455 * s + oy, w: 104 * s };
        drawPhotos(res.appC.getContext('2d'), f);
        const x = icon.x - icon.w / 2, y = icon.y - icon.w / 2;
        const rx = x + (0 - x) * openP, ry = y + (0 - y) * openP, rw = icon.w + (cw - icon.w) * openP, rh = icon.w + (ch - icon.w) * openP;
        c.save(); c.globalAlpha = Math.min(1, openP * 2.5); c.beginPath(); c.roundRect(rx, ry, rw, rh, 24 * TEX * (1 - openP)); c.clip();
        c.drawImage(res.appC, rx, ry, rw, rh); c.restore();
      }
      // touch ripples
      const ripple = (t0, px, py) => { const p = lin(f, t0, t0 + 12); if (p <= 0 || p >= 1) return;
        c.fillStyle = `rgba(255,255,255,${0.45 * (1 - p)})`; c.beginPath(); c.arc(px, py, (18 + 50 * p) * TEX, 0, 7); c.fill(); };
      ripple(TL.tapApp, 460 * s + ox, 455 * s + oy);
      ripple(TL.tapPhoto, 18 * TEX + 1.5 * 96 * TEX, 104 * TEX + 0.5 * 96 * TEX + 96 * TEX);
      // home gesture bar while the app is up
      if (openP > 0.9) { c.fillStyle = 'rgba(255,255,255,.85)'; c.fillRect(cw / 2 - 70 * TEX, ch - 10 * TEX - 40 * TEX * lin(f, TL.home[0] - 6, TL.home[0] + 4), 140 * TEX, 5 * TEX); }
    }
    // screen on/off: wakes at the start, switches off as the phone closes
    const bright = r(f, TL.wake[0], TL.wake[1]) * (1 - r(f, TL.fold[0], TL.fold[0] + 20));
    c.fillStyle = `rgba(0,0,0,${1 - bright})`; c.fillRect(0, 0, cw, ch);
    res.innerT.needsUpdate = true;
  }
  // ----- cover screen -----
  {
    const c = res.coverC.getContext('2d'), cw = res.coverC.width, ch = res.coverC.height;
    drawLock(c, cw, ch, f);
    c.fillStyle = `rgba(0,0,0,${1 - r(f, TL.coverWake[0], TL.coverWake[1])})`; c.fillRect(0, 0, cw, ch);
    // punch-hole camera, top outer corner (right after the turn)
    c.fillStyle = '#000'; c.beginPath(); c.arc(cw - 34 * TEX, 30 * TEX, 9 * TEX, 0, 7); c.fill();
    res.coverT.needsUpdate = true;
  }

  const halfMesh = (side) => {
    const L = side === 'L', h = L ? res.L : res.R;
    return (
      <group rotation={[0, rad(L ? fold : -fold), 0]}>
        <mesh geometry={h.body} material={[res.glass, res.metal]} position={[0, 0, -(T - 3)]} />
        <mesh geometry={h.screen} material={res.innerMat} position={[0, 0, 0.6]} />
        {/* outer face: cover screen on the left half, camera back on the right half */}
        <group position={[L ? -HW / 2 : HW / 2, 0, -T - 0.6]} rotation={[0, Math.PI, 0]}>
          <mesh geometry={h.outer} material={L ? res.coverMat : res.backMat} />
        </group>
      </group>
    );
  };

  return (
    // world origin = centre of the 1080x1920 frame (the camera looks at it); 1 unit = 1 px on the z=0 plane
    <group position={[HINGE - W / 2, H / 2 - CY, -zc]}>
      <group position={[0, 0, zc]} rotation={[0, rad(turn), 0]}>
        <group position={[0, 0, -zc]}>
          {halfMesh('L')}
          {halfMesh('R')}
        </group>
      </group>
    </group>
  );
};

// ---------- whole scene ----------
export const DuoMovie = () => {
  const f = useCurrentFrame();
  const [assets, setAssets] = useState(null);
  const [handle] = useState(() => delayRender('duo assets'));
  React.useEffect(() => {
    const img = new Image(); img.src = staticFile('duo/home.jpg');
    const fonts = [
      new FontFace('Sora', `url(${staticFile('fonts/sora-latin-600-normal.woff2')})`, { weight: '600' }),
      new FontFace('Plex Sans', `url(${staticFile('fonts/ibm-plex-sans-latin-500-normal.woff2')})`, { weight: '500' }),
    ];
    Promise.all([new Promise((ok, no) => { img.onload = ok; img.onerror = no; }), ...fonts.map((x) => x.load().then((ff) => document.fonts.add(ff)))])
      .then(() => { setAssets({ img }); continueRender(handle); });
  }, [handle]);

  const fold = 90 * r(f, TL.fold[0], TL.fold[1]);
  const turn = 90 * r(f, TL.turn[0], TL.turn[1]);
  const c = Math.cos((fold * Math.PI) / 180);
  const reach = Math.max(c * HW, (HW / 2) * Math.sin((turn * Math.PI) / 180), 125);
  const leftHand = { transform: `translateX(${HINGE - reach - PH.x}px)` };
  const rightHand = { transform: `translateX(${HINGE + reach - (PH.x + PH.w)}px)` };
  const thumbsOnTop = fold < 20 || turn > 80;
  const thumbs = <><Svg html={P['left-thumb']} style={leftHand} /><Svg html={P['right-thumb']} style={rightHand} /></>;

  return (
    <AbsoluteFill style={{ background: '#0b1020', overflow: 'hidden' }}>
      <Svg html={`<defs>${P.defs}</defs>${P.background}`} />
      <Svg html={ARM_EXT_L + P['left-hand-and-forearm']} style={leftHand} />
      <Svg html={ARM_EXT_R + P['right-hand-and-forearm']} style={rightHand} />
      {!thumbsOnTop && thumbs}
      <ThreeCanvas width={W} height={H} style={{ position: 'absolute', inset: 0 }}
        camera={{ fov: (2 * Math.atan(960 / 2600) * 180) / Math.PI, position: [0, 0, 2600], near: 10, far: 9000 }}
        gl={{ antialias: true, alpha: true }}>
        <Env />
        <ambientLight intensity={0.35} />
        <directionalLight position={[-1400, 1200, 2200]} intensity={2.2} />
        <directionalLight position={[2200, -300, 900]} intensity={0.9} color="#9fb8ff" />
        {assets && <Phone f={f} homeImg={assets.img} />}
      </ThreeCanvas>
      {thumbsOnTop && thumbs}
    </AbsoluteFill>
  );
};
