import React, { useLayoutEffect, useMemo, useRef } from 'react';
import { AbsoluteFill, staticFile, useCurrentFrame } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree, useLoader } from '@react-three/fiber';
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing';
import * as THREE from 'three';
import { DOG_N } from './dog-tiles';

/* Part 2 v6c: the sharp photo lies as a tile picture, bursts from the middle, the pieces FLY (no landing), gather into a 3D cloud ring
   facing the camera, and the next shot (PktStoryV) takes one packet out of that ring and opens it as the card. The camera starts above the photo,
   moves slowly down and round with the pieces, then settles in front of the ring. 9:16. */
export const SHATTER_FRAMES = 120;
const warp = (T: number) => (T < 1.0 ? T : T < 3.0 ? 1.0 + (T - 1.0) * 0.6 : T < 4.0 ? 2.2 + (T - 3.0) * 1.2 : 3.4 + (T - 4.0));   // slow motion through the break
const N = DOG_N, COUNT = N * N, SZ = 4.5, S = SZ / N, G = 2.4, RY = 1.6;
const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); };
const lerp = (a: number, b: number, u: number) => a + (b - a) * u;
const AMBER = ['#ffd27a', '#f2a93a', '#d9921f', '#ffe3a0'].map((c) => new THREE.Color(c));
const NUMS = Array.from({ length: 40 }, (_, q) => q * 47 + 11);
const numTex = (n: number) => { const c = document.createElement('canvas'); c.width = 128; c.height = 64; const g = c.getContext('2d')!; g.fillStyle = '#c98a22'; g.fillRect(0, 0, 128, 64); g.fillStyle = '#3a2208'; g.font = '800 44px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('#' + n, 64, 34); const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; return x; };

const Cam: React.FC<{ t: number }> = ({ t }) => { const { camera } = useThree(); useLayoutEffect(() => {
  const k = sm((t - 0.2) / 2.6), f = sm((t - 2.2) / 1.2);                  // k: from above the photo down and round with the pieces, f: settle in front of the ring
  const elev = lerp(lerp(78, 28, k), 6, f) * Math.PI / 180, az = lerp(lerp(0, 34, k), 0, f) * Math.PI / 180, dist = lerp(lerp(11.8, 7.5, k), 10.8, f), ty = lerp(lerp(0, 0.9, k), RY, f), roll = -0.14 * Math.sin(Math.PI * k) * (1 - f);
  camera.position.set(dist * Math.cos(elev) * Math.sin(az), ty + dist * Math.sin(elev), dist * Math.cos(elev) * Math.cos(az)); camera.up.set(0, 1, 0); camera.lookAt(0, ty, lerp(0, -0.3, k * (1 - f))); camera.rotateZ(roll);
  (camera as THREE.PerspectiveCamera).fov = lerp(42, 50, k * (1 - f)) + 0 * f; (camera as THREE.PerspectiveCamera).updateProjectionMatrix(); }, [t, camera]); return null; };

const Tiles: React.FC<{ t: number }> = ({ t }) => {
  const ref = useRef<THREE.InstancedMesh>(null), plates = useRef<THREE.Mesh[]>([]);
  const photo = useLoader(THREE.TextureLoader, staticFile('dog-photo.png')); useMemo(() => { photo.colorSpace = THREE.SRGBColorSpace; photo.anisotropy = 8; photo.minFilter = THREE.LinearMipmapLinearFilter; photo.generateMipmaps = true; photo.needsUpdate = true; }, [photo]);
  const uvOff = useMemo(() => { const a = new Float32Array(COUNT * 2); for (let i = 0; i < COUNT; i++) { a[i * 2] = (i % N) / N; a[i * 2 + 1] = 1 - (Math.floor(i / N) + 1) / N; } return new THREE.InstancedBufferAttribute(a, 2); }, []);
  const mat = useMemo(() => { const m = new THREE.MeshStandardMaterial({ map: photo, roughness: 0.4, metalness: 0.18 }); m.onBeforeCompile = (sh) => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uvOff;').replace('#include <uv_vertex>', '#include <uv_vertex>\n#ifdef USE_MAP\n vMapUv = vec2(uv.x, uv.y) * (1.0 / ' + N.toFixed(1) + ') + uvOff;\n#endif'); }; return m; }, [photo]);
  const tex = useMemo(() => NUMS.map((n) => numTex(n)), []), pi = useMemo(() => new Map(NUMS.map((n, q) => [n * 3 % COUNT, q])), []);
  const rnd = useMemo(() => { let a = 987654321; const R = () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let q = Math.imul(a ^ (a >>> 15), 1 | a); q = (q + Math.imul(q ^ (q >>> 7), 61 | q)) ^ q; return ((q ^ (q >>> 14)) >>> 0) / 4294967296; }; return Array.from({ length: COUNT }, () => [R(), R(), R(), R(), R(), R()]); }, []);
  useLayoutEffect(() => {
    const m = ref.current!, o = new THREE.Object3D(), col = new THREE.Color(), u2 = sm((t - 2.15) / 1.15), spin = 0.55 * Math.sin(t * 0.9) * (1 - sm((t - 3.0) / 0.5));
    for (let i = 0; i < COUNT; i++) {
      const ix = i % N, iy = Math.floor(i / N), x0 = (ix - (N - 1) / 2) * S, z0 = (iy - (N - 1) / 2) * S, [h1, h2, h3, h4, h5, h6] = rnd[i];
      const r = Math.hypot(x0, z0) / (SZ * 0.55), t0 = 1.05 + r * 0.9 + h1 * 0.25, tau = Math.max(0, t - t0);
      const vy = 2.2 + h2 * 3.2 * (1.15 - Math.min(1, r)), ang = Math.atan2(z0, x0) + (h3 - 0.5) * 1.0, vh = 0.6 + h4 * 1.6;
      let px = x0 + Math.cos(ang) * vh * tau, pz = z0 + Math.sin(ang) * vh * tau, py = Math.max(0.03, 0.03 + vy * tau - 0.5 * G * tau * tau);     // flying, no landing
      let rx = (h2 - 0.5) * 14 * tau, ry = (h3 - 0.5) * 14 * tau, rz = (h5 - 0.5) * 14 * tau;
      const u = sm(tau / 0.55); let sx = S * 0.995 + (0.17 - S * 0.995) * u, sy = S * 0.3 + (0.05 - S * 0.3) * u, sz = S * 0.995 + (0.11 - S * 0.995) * u;
      col.set(1, 1, 1); if (u > 0) col.lerp(AMBER[Math.floor(h6 * 4) % 4], u * 0.85);
      if (u2 > 0) {   // gather into the 3D cloud ring that faces the camera
        const th = h1 * Math.PI * 2 + t * 0.5, rho = 1.25 + Math.sqrt(h2) * 1.05, lx = Math.cos(th) * rho, ly = Math.sin(th) * rho, lz = (h3 - 0.5) * 1.5;
        const cx = lx * Math.cos(spin) + lz * Math.sin(spin), cz = -lx * Math.sin(spin) + lz * Math.cos(spin);
        px = lerp(px, cx, u2); py = lerp(py, RY + ly, u2); pz = lerp(pz, cz, u2); rx = lerp(rx, Math.PI / 2, u2); ry = lerp(ry, 0, u2); rz = lerp(rz, th + Math.PI / 2, u2);
      }
      o.position.set(px, py, pz); o.rotation.set(rx, ry, rz); o.scale.set(sx, sy, sz); o.updateMatrix(); m.setMatrixAt(i, o.matrix); m.setColorAt(i, col);
      const q = pi.get(i); if (q !== undefined && plates.current[q]) { const pl = plates.current[q]; pl.position.copy(o.position); pl.quaternion.copy(o.quaternion); pl.rotateX(-Math.PI / 2); pl.translateZ(sy * 0.5 + 0.004); pl.scale.set(sx * 0.92, sz * 0.92, 1); pl.visible = tau > 0.5; }
    }
    m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true;
  }, [t, rnd, pi]);
  return <><instancedMesh ref={ref} args={[undefined, undefined, COUNT]}><boxGeometry args={[1, 1, 1]}><primitive object={uvOff} attach="attributes-uvOff" /></boxGeometry><primitive object={mat} attach="material" /></instancedMesh>
    {NUMS.map((n, q) => <mesh key={q} ref={(r) => { if (r) plates.current[q] = r; }}><planeGeometry args={[1, 1]} /><meshBasicMaterial map={tex[q]} toneMapped={false} /></mesh>)}</>;
};

export const PhotoShatter3D: React.FC = () => {
  const f = useCurrentFrame(), t = warp(f / 30);
  return (<AbsoluteFill style={{ background: '#04061a' }}>
    <ThreeCanvas width={1080} height={1920} gl={{ antialias: true }} camera={{ fov: 42, near: 0.1, far: 120 }}>
      <color attach="background" args={['#04061a']} /><fog attach="fog" args={['#04061a', 12, 30]} /><Cam t={t} />
      <ambientLight intensity={0.85} /><directionalLight position={[3, 7, 6]} intensity={1.9} color="#fff1d8" /><directionalLight position={[-6, 3, -4]} intensity={0.6} color="#7f96ff" /><pointLight position={[0, 2.5, 1.5]} intensity={14} color="#ffb454" distance={9} />
      <mesh rotation-x={-Math.PI / 2}><planeGeometry args={[60, 60]} /><meshStandardMaterial color="#05071c" roughness={0.9} metalness={0.05} /></mesh>
      <Tiles t={t} />
      <EffectComposer><Bloom intensity={0.3} luminanceThreshold={0.9} luminanceSmoothing={0.2} mipmapBlur /><Vignette eskil={false} offset={0.25} darkness={0.7} /></EffectComposer>
    </ThreeCanvas>
  </AbsoluteFill>);
};
