import React, { useLayoutEffect, useMemo, useRef } from 'react';
import { AbsoluteFill, useCurrentFrame, staticFile } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree, useLoader } from '@react-three/fiber';
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing';
import * as THREE from 'three';
import { hash } from '../lib/anim';
import { FONT } from '../lib/palette';
import { DogPhoto } from './Story';
import { DogBetter } from './DogBetter';
import { CatPhoto } from './CatPhoto';
/* Part 2 arrival, REAL 3D (Harsh: the flat board did not look real): numbered gold packets fall in the wrong order, tumble, land with a bounce in a numbered grid; three stay missing (big red numbers float above their slots, the camera comes close); they arrive; the packets turn into the whole photo. 9:16. */
const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); }, lp = (a: number, b: number, u: number) => a + (b - a) * u;
export const REAL_FRAMES = 420;
const COLS = 18, ROWS = 45, NT = COLS * ROWS, SW = 2.24, SH = 1.12,   /* 29 Nov: the SAME small rectangles as the break (18 x 45, twice as wide as tall) */
  BW = COLS * SW, BH = ROWS * SH, FALL = 0.85, TL = 6.7, REST = 0.1;   /* 29 Nov: the SAME chunky gold-edged pieces as in the break (thickness and edge colour match) */ //   // thin cards, not bricks (Harsh)
const LOST = [24 * COLS + 8, 26 * COLS + 9, 28 * COLS + 10];
const rank = Array.from({ length: NT }).map((_, i) => i).sort((a, b) => hash(a + 900) - hash(b + 900)), rk = new Array(NT); rank.forEach((n, r) => { rk[n] = r; });
const SX = (n: number) => ((n % COLS) + 0.5) * SW - BW / 2, SZ = (n: number) => (Math.floor(n / COLS) + 0.5) * SH - BH / 2;
const TA = (n: number) => (LOST.indexOf(n) >= 0 ? TL + LOST.indexOf(n) * 0.25 : 0.4 + (rk[n] / NT) * 4.6);
const lab = (n: number) => String(Math.round((n * 2000) / NT) + 1).padStart(4, '0');
const cv = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const plateTex = () => { const c = cv(COLS * 96, ROWS * 62), g = c.getContext('2d')!; g.fillStyle = '#070b24'; g.fillRect(0, 0, c.width, c.height); g.textAlign = 'center'; g.font = '700 22px "IBM Plex Mono", monospace';
  for (let n = 0; n < NT; n++) { const x = (n % COLS) * 96, y = Math.floor(n / COLS) * 62; g.strokeStyle = '#141f4c'; g.lineWidth = 2; g.strokeRect(x + 3, y + 3, 90, 56); g.fillStyle = '#1d2a60'; g.fillText('#' + lab(n), x + 48, y + 38); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
/* the top of every packet is a small copy of our packet card (beige body, purple header with its number, detail lines, colour chips) */
const atlasTex = (_txt: string) => { const c = cv(COLS * 96, ROWS * 62), g = c.getContext('2d')!; g.textBaseline = 'middle';
  for (let n = 0; n < NT; n++) { const x = (n % COLS) * 96, y = Math.floor(n / COLS) * 62;
    g.fillStyle = '#e6dfd0'; g.fillRect(x, y, 96, 62); const hd = g.createLinearGradient(0, y, 0, y + 25); hd.addColorStop(0, '#3a2046'); hd.addColorStop(1, '#1e0f2a'); g.fillStyle = hd; g.fillRect(x, y, 96, 25); g.fillStyle = '#f0b23a'; g.fillRect(x, y + 25, 96, 2.5);
    g.fillStyle = '#e8b84a'; g.beginPath(); g.roundRect(x + 6, y + 7, 12, 11, 2); g.fill(); g.fillStyle = '#ffd38a'; g.font = '800 20px "IBM Plex Mono", monospace'; g.textAlign = 'right'; g.fillText('#' + lab(n), x + 91, y + 14);
    [['#c2412b', 34], ['#2a6fb0', 44], ['#9a6a14', 54]].forEach(([col, yy]: any, q) => { g.fillStyle = col; g.beginPath(); g.roundRect(x + 6, y + yy - 3, 7, 7, 2); g.fill(); g.fillStyle = '#24102a'; g.beginPath(); g.roundRect(x + 17, y + yy - 2, 40 - q * 7, 4.5, 2); g.fill(); g.fillStyle = col; g.globalAlpha = 0.85; g.beginPath(); g.roundRect(x + 66, y + yy - 4, 24, 8, 4); g.fill(); g.globalAlpha = 1; }); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
/* a missing packet: a neat red tag "MISSING #1089" with a pointer, floating over its empty slot */
const redTex = (txt: string) => { const c = cv(512, 200), g = c.getContext('2d')!; g.shadowColor = 'rgba(255,50,70,.8)'; g.shadowBlur = 22; const gr = g.createLinearGradient(0, 20, 0, 150); gr.addColorStop(0, '#5a1420'); gr.addColorStop(1, '#2a0810'); g.fillStyle = gr; g.beginPath(); g.roundRect(20, 35, 440, 130, 30); g.fill(); g.shadowBlur = 0; g.fillStyle = '#ff5a68'; g.beginPath(); g.moveTo(458, 76); g.lineTo(506, 100); g.lineTo(458, 124); g.fill();
  g.strokeStyle = '#ff5a68'; g.lineWidth = 6; g.beginPath(); g.roundRect(20, 35, 440, 130, 30); g.stroke(); 
  g.fillStyle = '#ff5a68'; g.beginPath(); g.roundRect(38, 53, 12, 94, 6); g.fill(); g.textAlign = 'center'; g.fillStyle = '#ffb0b6'; g.font = '800 34px Manrope, sans-serif'; g.fillText('MISSING', 246, 85); g.fillStyle = '#fff'; g.font = '900 62px "IBM Plex Mono", monospace'; g.fillText(txt, 246, 145);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
const slotTex = () => { const c = cv(224, 144), g = c.getContext('2d')!; g.fillStyle = 'rgba(255,60,80,.16)'; g.beginPath(); g.roundRect(8, 8, 208, 128, 14); g.fill(); g.setLineDash([22, 14]); g.strokeStyle = '#ff5a68'; g.lineWidth = 9; g.beginPath(); g.roundRect(8, 8, 208, 128, 14); g.stroke(); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
const K = [
  { t: 0, p: [-14, 17, 25], l: [0, 0, -2], f: 46 }, { t: 2.6, p: [-6, 8, 19], l: [-1, 0, 2], f: 44 }, { t: 4.7, p: [2, 7, 19], l: [0.4, 0, 4], f: 42 },
  { t: 6.2, p: [0.6, 8.6, 17.5], l: [0.56, 0.2, 3.9], f: 42 }, { t: 7.7, p: [0.6, 9, 18], l: [0.56, 0.2, 3.9], f: 42 }, { t: 9.3, p: [0, 112, 5.0], l: [0, 0, 4.6], f: 36 },
];
const camAt = (t: number) => { let i = 0; while (i < K.length - 2 && t > K[i + 1].t) i++; const a = K[i], b = K[i + 1], u = sm((t - a.t) / (b.t - a.t)); return { p: a.p.map((v, j) => lp(v, b.p[j], u)) as number[], l: a.l.map((v, j) => lp(v, b.l[j], u)) as number[], f: lp(a.f, b.f, u) }; };
const Cam: React.FC<{ t: number }> = ({ t }) => { const { camera } = useThree(); useLayoutEffect(() => { const c = camAt(t), cam = camera as THREE.PerspectiveCamera; cam.position.set(c.p[0], c.p[1], c.p[2]); cam.fov = c.f; cam.near = 0.05; cam.far = 400; cam.lookAt(c.l[0], c.l[1], c.l[2]); cam.updateProjectionMatrix(); }, [t, camera]); return null; };
const dummy = new THREE.Object3D(), labelLocal = new THREE.Matrix4().compose(new THREE.Vector3(0, REST + 0.02, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI / 2, 0, 0)), new THREE.Vector3(1, 1, 1)), labelBack = new THREE.Matrix4().compose(new THREE.Vector3(0, -REST - 0.02, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), new THREE.Vector3(1, 1, 1)), mtmp = new THREE.Matrix4();
const Scene: React.FC<{ t: number; pal: string }> = ({ t, pal }) => {
  const PAL = PALS[pal] || PALS.gold;
  const plate = useMemo(plateTex, []), photoT = useLoader(THREE.TextureLoader, staticFile('dog-photo-tall.png')), atlas = useMemo(() => { /* 29 Nov: the arriving pieces are the SAME numbered photo rectangles as in the break */ const c = cv(COLS * 120, ROWS * 60), g = c.getContext('2d')!; g.drawImage(photoT.image as any, 0, 0, c.width, c.height); for (let n = 0; n < NT; n++) { const x = (n % COLS) * 120, y = Math.floor(n / COLS) * 60; g.strokeStyle = 'rgba(255,214,140,.6)'; g.lineWidth = 2.5; g.strokeRect(x + 1.5, y + 1.5, 117, 57); g.fillStyle = 'rgba(22,10,32,.86)'; g.beginPath(); g.roundRect(x + 5, y + 5, 58, 22, 6); g.fill(); g.fillStyle = '#ffc24a'; g.font = '800 16px monospace'; g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillText('#' + lab(n), x + 9, y + 17); } const tt = new THREE.CanvasTexture(c); tt.colorSpace = THREE.SRGBColorSpace; tt.anisotropy = 8; return tt; }, [photoT]), reds = useMemo(() => LOST.map((n) => redTex('#' + lab(n))), []), slot = useMemo(slotTex, []);
  const inst = useRef<THREE.InstancedMesh>(null), labm = useRef<THREE.InstancedMesh>(null), labb = useRef<THREE.InstancedMesh>(null);
  const uvOff = useMemo(() => { const a = new Float32Array(NT * 2); for (let n = 0; n < NT; n++) { a[n * 2] = (n % COLS) / COLS; a[n * 2 + 1] = 1 - (Math.floor(n / COLS) + 1) / ROWS; } return new THREE.InstancedBufferAttribute(a, 2); }, []);
  const labGeo = useMemo(() => { const g = new THREE.PlaneGeometry(SW * 0.955, SH * 0.93); g.setAttribute('uvOff', uvOff); return g; }, [uvOff]);
  const labMat = useMemo(() => new THREE.ShaderMaterial({ transparent: true, uniforms: { map: { value: atlas } }, vertexShader: `attribute vec2 uvOff; varying vec2 vUv; void main(){ vUv = uv * vec2(${(1 / COLS).toFixed(6)}, ${(1 / ROWS).toFixed(6)}) + uvOff; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }`, fragmentShader: 'uniform sampler2D map; varying vec2 vUv; void main(){ vec4 c = texture2D(map, vUv); float l = dot(c.rgb, vec3(0.3, 0.59, 0.11)); gl_FragColor = vec4(mix(c.rgb, vec3(l) * vec3(1.25, 0.86, 0.36), 0.5) * vec3(0.9, 0.74, 0.5), c.a); \n#include <colorspace_fragment>\n }'   /* 29 Nov: the same warm dark-gold colour as the flying pieces in the break */ }), [atlas]);
  useLayoutEffect(() => { const m = inst.current, l = labm.current; if (!m || !l) return; const col = new THREE.Color();
    for (let n = 0; n < NT; n++) { const ta = TA(n), u = (t - ta) / FALL; let heat = 0, fall = 0;
      if (u < 0) { dummy.position.set(0, -60, 0); dummy.scale.setScalar(0.0001); dummy.rotation.set(0, 0, 0); }
      else if (u < 1) { const e = 1 - u * u, hh = 14 + 22 * hash(n + 3); fall = 1; dummy.position.set(SX(n) + (hash(n + 4) - 0.5) * 7 * e, REST + hh * e, SZ(n) + (hash(n + 5) - 0.5) * 7 * e); dummy.rotation.set((hash(n + 6) - 0.5) * 9 * e, (hash(n + 7) - 0.5) * 9 * e, (hash(n + 8) - 0.5) * 9 * e); const cc = camAt(t).p, dd = Math.hypot(dummy.position.x - cc[0], dummy.position.y - cc[1], dummy.position.z - cc[2]); dummy.scale.setScalar(dd < 7 ? 0.0001 : Math.min(1, (dd - 7) / 3)); }   // a falling card never passes right in front of the lens (it filled the screen for one frame: a flash)
      else { const s = t - ta - FALL; heat = Math.exp(-4.5 * s); dummy.position.set(SX(n), REST + 0.06 * Math.exp(-8 * s) * Math.abs(Math.sin(15 * s)), SZ(n)); dummy.rotation.set(0, 0, 0); dummy.scale.setScalar(1); }
      dummy.updateMatrix(); m.setMatrixAt(n, dummy.matrix); mtmp.multiplyMatrices(dummy.matrix, labelLocal); l.setMatrixAt(n, mtmp); if (labb.current) { mtmp.multiplyMatrices(dummy.matrix, labelBack); labb.current.setMatrixAt(n, mtmp); }
      { const c0 = fall ? PAL.fall : PAL.base; col.setRGB(lerp3(c0[0], PAL.hot[0], heat), lerp3(c0[1], PAL.hot[1], heat), lerp3(c0[2], PAL.hot[2], heat)); } m.setColorAt(n, col); }
    m.instanceMatrix.needsUpdate = true; l.instanceMatrix.needsUpdate = true; if (labb.current) labb.current.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }, [t]);
  const miss = sm((t - 2.6) / 0.3) * (1 - sm((t - TL - 0.7) / 0.3)), bl = 0.5 + 0.5 * Math.sin(t * 10), ph = sm((t - 8.3) / 1.3);
  return (<>
    <mesh rotation-x={-Math.PI / 2}><planeGeometry args={[BW, BH]} /><meshBasicMaterial map={plate} toneMapped={false} /></mesh>
    <mesh rotation-x={-Math.PI / 2} position={[0, 0.006, 0]}><planeGeometry args={[BW, BH]} /><meshBasicMaterial color="#ffa53a" transparent opacity={0} depthWrite={false} toneMapped={false} />   {/* 29 Nov: no warm glow, the board behind stays BLUE until the photo forms (Harsh) */}</mesh>
    <mesh rotation-x={-Math.PI / 2} position={[0, -0.05, 0]}><planeGeometry args={[BW + 6, BH + 6]} /><meshBasicMaterial color="#050818" /></mesh>
    <instancedMesh ref={inst} args={[undefined as any, undefined as any, NT]} frustumCulled={false}><boxGeometry args={[SW * 0.97, REST * 2, SH * 0.95]} /><meshStandardMaterial color="#ffffff" roughness={0.32} metalness={0.25} emissive={PAL.emis} emissiveIntensity={0.3} /></instancedMesh>
    <instancedMesh ref={labm} args={[undefined as any, undefined as any, NT]} frustumCulled={false} geometry={labGeo} material={labMat} />
    <instancedMesh ref={labb} args={[undefined as any, undefined as any, NT]} frustumCulled={false} geometry={labGeo} material={labMat} />
    {LOST.map((n, i) => miss > 0.01 && <group key={n} position={[SX(n), 0, SZ(n)]}>
      <mesh position={[0, 0.014, 0]} rotation-x={-Math.PI / 2}><planeGeometry args={[SW * 0.98, SH * 0.97]} /><meshBasicMaterial color="#1c0710" transparent opacity={miss} toneMapped={false} /></mesh>
      <mesh position={[0, 0.03, 0]} rotation-x={-Math.PI / 2}><planeGeometry args={[SW, SH]} /><meshBasicMaterial map={slot} transparent opacity={miss * (0.6 + 0.4 * bl)} depthWrite={false} toneMapped={false} /></mesh>
      <mesh position={[0, 0.02, 0]} rotation-x={-Math.PI / 2}><circleGeometry args={[1.5, 28]} /><meshBasicMaterial color="#ff2a3a" transparent opacity={miss * (0.08 + 0.1 * bl)} depthWrite={false} /></mesh>
      <sprite renderOrder={50} position={[-2.2, 0.95 + Math.sin(t * 3 + i) * 0.05, 0]} scale={[1.9, 0.74, 1]}><spriteMaterial map={reds[i]} transparent opacity={miss} depthWrite={false} depthTest={false} toneMapped={false} /></sprite></group>)}
  </>); };
export const PALS: Record<string, { base: number[]; fall: number[]; hot: number[]; emis: string; text: string }> = {
  card: { base: [0.5, 0.3, 0.09], fall: [0.5, 0.3, 0.09], hot: [1, 0.86, 0.5], emis: '#2a1804', text: '#2a1636' },   // soft gold edge, the colour of the locked card's frame
  gold: { base: [1, 0.74, 0.2], fall: [0.62, 0.46, 0.12], hot: [1, 0.97, 0.7], emis: '#7a4a08', text: '#3a2008' },
  amber: { base: [0.9, 0.53, 0.05], fall: [0.6, 0.34, 0.04], hot: [0.95, 0.78, 0.32], emis: '#4a2202', text: '#2e1002' },
  cyan: { base: [0.22, 0.72, 1], fall: [0.12, 0.42, 0.62], hot: [0.85, 0.97, 1], emis: '#0a4a7a', text: '#04203a' },
  violet: { base: [0.62, 0.42, 1], fall: [0.36, 0.24, 0.62], hot: [0.95, 0.9, 1], emis: '#3a1a7a', text: '#160a3a' },
  teal: { base: [0.12, 0.85, 0.7], fall: [0.07, 0.5, 0.42], hot: [0.85, 1, 0.97], emis: '#066a5a', text: '#03231d' },
};
const lerp3 = (a: number, b: number, u: number) => a + (b - a) * u;
export const ArriveReal: React.FC<{ pal?: string; cat?: 'dog' | 'dark' | 'gold' }> = ({ pal = 'card', cat = 'dog' }) => {
  const Photo: React.FC<{ tallP?: boolean }> = ({ tallP }) => { const tt = useCurrentFrame() / 30, bv = Math.max(0, 1 - Math.abs((tt - 12.15) / 0.12))   /* ONE blink only (Harsh) */; return (cat === 'dog' ? <DogBetter blink={Math.min(1, bv * 1.4)} tall={!!tallP} /> : <CatPhoto gold={cat === 'gold'} />); }; const f = useCurrentFrame(), t = f / 30, ms = Math.round(lp(62, 65, sm((t - 0.3) / 9.6)));
  let landed = 0; const got: boolean[] = []; for (let n = 0; n < NT; n++) { const g = t >= TA(n) + FALL; got.push(g); if (g) landed++; }
  const count = NT - landed <= LOST.length ? 2000 - (NT - landed) : Math.min(1996, Math.round((2000 * landed) / NT)), pct = landed >= NT ? 100 : Math.min(99, Math.floor((100 * landed) / NT)), TWd = 230 / COLS, THd = 230 / ROWS, hot = t < TL + 0.7 && landed >= NT - LOST.length;
  const cap = (txt: string, o: number) => <div style={{ position: 'absolute', left: 0, right: 0, top: 1700, display: 'flex', justifyContent: 'center', opacity: o }}><div style={{ padding: '16px 36px', borderRadius: 40, background: '#2a1630', border: '3px solid #ffb454', font: `800 46px/1 ${FONT.ui}`, color: '#fff1dc', textAlign: 'center' }}>{txt}</div></div>;
  return (<AbsoluteFill style={{ background: '#03051a' }}>
    <ThreeCanvas width={1080} height={1920} gl={{ antialias: true }} camera={{ fov: 44, near: 0.05, far: 400 }}>
      <Cam t={t} /><color attach="background" args={['#03051a']} /><fog attach="fog" args={['#03051a', 70, 260]} />
      <ambientLight intensity={0.7} color="#ffe8cc" /><directionalLight position={[6, 14, 8]} intensity={1.2} color="#ffdca8" /><pointLight position={[0, 6, 0]} intensity={40} color="#ffb454" distance={50} /><pointLight position={[0.5, 4, 8]} intensity={70} color="#ffa63a" distance={26} decay={1.6} />
      <Scene t={t} pal={pal} />
      <EffectComposer><Bloom intensity={0.7} luminanceThreshold={0.78} luminanceSmoothing={0.25} mipmapBlur /><Vignette eskil={false} offset={0.25} darkness={0.7} /></EffectComposer>
    </ThreeCanvas>
    <div style={{ position: 'absolute', left: 0, top: 0, opacity: sm((t - 0.5) / 0.4) * (1 - sm((t - 9.4) / 0.4)), transform: 'translate(300px, 6px) scale(0.78)', transformOrigin: '0 0' }}><svg width={1080} height={460} style={{ position: 'absolute', left: 0, top: 0 }}>
      <rect x={56} y={116} width={238} height={290} rx={16} fill="#0b1230" stroke="#4a63c8" strokeWidth={3} /><svg x={60} y={120} width={230} height={230} viewBox="0 0 190 190"><Photo /></svg>
      {got.map((g, n) => g ? null : <rect key={n} x={60 + (n % COLS) * TWd} y={120 + Math.floor(n / COLS) * THd} width={TWd + 0.4} height={THd + 0.4} fill="#070b22" />)}
      <text x={175} y={392} textAnchor="middle" fill={pct >= 100 ? '#7dffb0' : '#ffd38a'} style={{ font: `900 40px ${FONT.ui}` }}>PHOTO {pct}%</text></svg></div>
    <div style={{ position: 'absolute', left: 0, top: 164, width: 1080, height: 1350, opacity: sm((t - 9.4) / 0.8), overflow: 'hidden', borderRadius: 6 }}><svg width={1080} height={1350} viewBox="0 -24 190 237.5"><Photo tallP /></svg>
      {(() => { const g = sm((t - 9.3) / 0.4) * (1 - sm((t - 10.5) / 0.8)); return g > 0.01 ? <svg width={1080} height={1350} style={{ position: 'absolute', left: 0, top: 0, opacity: g, filter: 'drop-shadow(0 0 5px #ffb347)' }}>
        {Array.from({ length: COLS + 1 }).map((_, k) => <line key={'v' + k} x1={(k * 1080) / COLS} y1={0} x2={(k * 1080) / COLS} y2={1350} stroke="#ffd68a" strokeWidth={2.6} />)}
        {Array.from({ length: ROWS + 1 }).map((_, k) => <line key={'h' + k} x1={0} y1={(k * 1350) / ROWS} x2={1080} y2={(k * 1350) / ROWS} stroke="#ffd68a" strokeWidth={2.2} />)}</svg> : null; })()}
    </div>
    <div style={{ position: 'absolute', left: 50, right: 50, top: 1560, textAlign: 'center', opacity: sm((t - 9.9) / 0.6), transform: `translateY(${(1 - sm((t - 9.9) / 0.6)) * 30}px)`, font: `900 80px/1.1 ${FONT.ui}`, color: '#fff', textShadow: '0 8px 24px rgba(0,0,0,.7)' }}>All of this can happen in the <span style={{ color: '#7fd4ff' }}>blink</span> of an eye.</div>
    <div style={{ position: 'absolute', left: 48, top: 330, opacity: 1 - sm((t - 9.4) / 0.4), padding: '16px 30px 16px 40px', borderRadius: 26, background: 'linear-gradient(#24357e, #0a1030)', border: `3.5px solid ${hot ? '#ff5a68' : t >= TL + 0.7 ? '#7dffb0' : '#ffc94a'}`, boxShadow: '0 10px 18px rgba(0,0,0,.6), inset 0 20px 20px rgba(255,255,255,.12)' }}><div style={{ position: 'absolute', left: 14, top: 14, bottom: 14, width: 9, borderRadius: 5, background: hot ? '#ff5a68' : t >= TL + 0.7 ? '#7dffb0' : '#ffc94a' }} />
      <div style={{ font: `900 84px/1 ${FONT.ui}`, color: hot ? '#ff7a84' : t >= TL + 0.7 ? '#7dffb0' : '#fff' }}>{count.toLocaleString('en-US')}<span style={{ font: `700 40px ${FONT.ui}`, color: '#cfd8ff' }}> / 2,000</span></div><div style={{ font: `700 32px ${FONT.ui}`, color: '#d6e4ff', marginTop: 4 }}>{hot ? '3 packets missing' : 'packets arrived'}</div></div>
    
  </AbsoluteFill>); };
