import React, { useLayoutEffect, useMemo, useRef } from 'react';
import { AbsoluteFill, staticFile, useCurrentFrame } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree, useLoader } from '@react-three/fiber';
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing';
import * as THREE from 'three';

/* Part 2 v6c: the sharp photo lies as a tile picture, bursts from the middle, the pieces FLY (no landing), gather into a 3D cloud ring
   facing the camera, and the next shot (PktStoryV) takes one packet out of that ring and opens it as the card. The camera starts above the photo,
   moves slowly down and round with the pieces, then settles in front of the ring. 9:16. */
export const SHATTER_FRAMES = 300;   // 29 Nov (3): ONE screen for the whole packets part: break, float, pick one packet, it opens in gold with its details (the separate blue card clip is gone)
const warp = (T: number) => (T < 0.8 ? T : T < 2.6 ? 0.8 + (T - 0.8) * 0.75 : T < 3.1 ? 2.15 + (T - 2.6) * 1.3 : T < 3.6 ? 2.8 + (T - 3.1) * 0.5 : T < 4.2 ? 3.05 + (T - 3.6) * 0.6 : 3.41 + (T - 4.2) * 0.22);   // slower through the break, then 0.5 s of real slow motion on the floating pieces, then the zoom
const N = 18, NZ = 45, HI = 414, SR = 5.625 / 45,   /* 29 Nov (2): SMALL RECTANGLES, 18 x 45 pieces twice as wide as tall; SR = piece height */
 //   /* 29 Nov: CHUNKY numbered photo tiles (Harsh's 15 Nov look), 12 x 15; tile HI is the one the camera flies to */
  COUNT = N * NZ, SZ = 4.5, S = SZ / N;   // 44 x 55 tiles: the tall 4:5 photo
const G = 2.4, RY = 4.3;
const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); };
const lerp = (a: number, b: number, u: number) => a + (b - a) * u;
const AMBER = ['#ffd27a', '#f2a93a', '#d9921f', '#ffe3a0'].map((c) => new THREE.Color(c));
const NUMS = Array.from({ length: 40 }, (_, q) => q * 47 + 11);
const numTex = (n: number) => { const c = document.createElement('canvas'); c.width = 128; c.height = 64; const g = c.getContext('2d')!; g.fillStyle = '#c98a22'; g.fillRect(0, 0, 128, 64); g.fillStyle = '#3a2208'; g.font = '800 44px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('#' + n, 64, 34); const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; return x; };

const HERO = [0.2, RY + 0.3, 3.1];   // in FRONT of every other card (they reach z = 2.5), so nothing hides it   // the packet the camera flies to at the end (the card opens from it in the next shot)
/* the flying cards are small copies of the LOCKED packet details card (PacketsAnim AddressCard): beige body, purple header, three coloured rows, bar, barcode, green stamp, gold frame */
const CARD_NUMS = ['#1204', '#0087', '#0456', '#0931', '#1377', '#1650', '#1802', '#1999'];
const cardTex = () => { const c = document.createElement('canvas'); c.width = 2048; c.height = 640; const g = c.getContext('2d')!; for (let v = 0; v < 8; v++) { g.save(); g.translate((v % 4) * 512, Math.floor(v / 4) * 320); const rr = (x: number, y: number, w: number, h: number, r: number) => { g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
  const fr = g.createLinearGradient(0, 0, 512, 320); fr.addColorStop(0, '#ffe9a8'); fr.addColorStop(0.3, '#f0b23a'); fr.addColorStop(0.55, '#b8741a'); fr.addColorStop(1, '#f6c862'); g.fillStyle = fr; g.fillRect(0, 0, 512, 320);
  const bd = g.createLinearGradient(0, 10, 0, 310); bd.addColorStop(0, '#f8cf6a'); bd.addColorStop(1, '#e2a22e'); g.fillStyle = bd; rr(10, 10, 492, 300, 22); const hd = g.createLinearGradient(0, 10, 0, 76); hd.addColorStop(0, '#3a2046'); hd.addColorStop(1, '#1e0f2a'); g.fillStyle = hd; g.beginPath(); g.roundRect(10, 10, 492, 66, [22, 22, 0, 0]); g.fill(); g.fillStyle = '#f0b23a'; g.fillRect(10, 74, 492, 4);
  g.fillStyle = '#e8b84a'; rr(30, 28, 36, 28, 6); g.fillStyle = '#ffd38a'; g.font = '900 30px sans-serif'; g.textBaseline = 'middle'; g.fillText('PACKET', 80, 44); g.fillStyle = '#ffe9c0'; g.textAlign = 'right'; g.fillText(CARD_NUMS[v], 486, 44); g.textAlign = 'left';
  [['#c2412b', 96], ['#2a6fb0', 148], ['#9a6a14', 200]].forEach(([col, y]: any, q) => { g.fillStyle = col; rr(28, y, 34, 34, 8); g.fillStyle = '#24102a'; rr(74, y + 12, 200 - q * 14, 14, 4); g.fillStyle = '#8a7a66'; rr(74, y, 110, 7, 3); g.fillStyle = col; rr(370, y + 2, 116, 30, 15); if (q < 2) { g.fillStyle = '#cdb88e'; g.fillRect(28, y + 43, 458, 2); } });
  g.fillStyle = '#d3c6a8'; rr(28, 246, 458, 12, 6); g.fillStyle = '#f0b23a'; rr(28, 246, 276, 12, 6);
  g.fillStyle = '#24102a'; for (let k = 0; k < 34; k++) g.fillRect(28 + k * 6.4, 268, k % 3 ? 2 : 4, 30); g.fillStyle = '#2a9a62'; rr(318, 266, 168, 34, 8); g.fillStyle = '#f4fff8'; g.font = '900 18px sans-serif'; g.fillText('ENCRYPTED', 346, 284); g.restore(); }
  const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 8; return x; };
const Cam: React.FC<{ t: number; T: number }> = ({ t, T }) => { const { camera } = useThree(); useLayoutEffect(() => {
  const k = sm((t - 0.2) / 2.0), f = sm((t - 1.9) / 0.9), z = sm((T - 3.55) / 0.45);     // k: down and round with the pieces, f: settle in front, z: the zoom to one packet
  const elev = lerp(lerp(84, 16, k), 4, f) * Math.PI / 180, az = lerp(lerp(0, 34, k), 0, f) * Math.PI / 180, dist = lerp(lerp(10.5, 4.6, k), 10.8, f), ty = lerp(lerp(0, 0.9, k), RY, f), roll = -0.14 * Math.sin(Math.PI * k) * (1 - f);
  const px = dist * Math.cos(elev) * Math.sin(az), py = ty + dist * Math.sin(elev), pz = dist * Math.cos(elev) * Math.cos(az);
  camera.position.set(lerp(px, HERO[0], z), lerp(py, HERO[1], z), lerp(pz, HERO[2] + 1.5, z)); camera.up.set(0, 1, 0); camera.lookAt(lerp(0, HERO[0], z), lerp(ty, HERO[1], z), lerp(lerp(0, -0.3, k * (1 - f)), HERO[2], z)); camera.rotateZ(roll);
  (camera as THREE.PerspectiveCamera).fov = lerp(42, 50, k * (1 - f)); (camera as THREE.PerspectiveCamera).updateProjectionMatrix(); }, [t, T, camera]); return null; };

const Tiles: React.FC<{ t: number }> = ({ t }) => {
  const ref = useRef<THREE.InstancedMesh>(null), plates = useRef<THREE.Mesh[]>([]);
  const photo = useLoader(THREE.TextureLoader, staticFile('dog-photo-tall.png')); useMemo(() => { photo.colorSpace = THREE.SRGBColorSpace; photo.anisotropy = 8; photo.minFilter = THREE.LinearMipmapLinearFilter; photo.generateMipmaps = true; photo.needsUpdate = true; }, [photo]);
  const uvOff = useMemo(() => { const a = new Float32Array(COUNT * 2); for (let i = 0; i < COUNT; i++) { a[i * 2] = (i % N) / N; a[i * 2 + 1] = 1 - (Math.floor(i / N) + 1) / NZ; } return new THREE.InstancedBufferAttribute(a, 2); }, []);
  const tileMap = useMemo(() => { const c = document.createElement('canvas'); c.width = N * 120; c.height = NZ * 60; const g = c.getContext('2d')!; g.drawImage(photo.image as any, 0, 0, c.width, c.height); for (let i = 0; i < COUNT; i++) { const x = (i % N) * 120, y = Math.floor(i / N) * 60; g.strokeStyle = 'rgba(255,214,140,.55)'; g.lineWidth = 2.5; g.strokeRect(x + 1.5, y + 1.5, 117, 57); g.fillStyle = 'rgba(22,10,32,.86)'; g.beginPath(); g.roundRect(x + 5, y + 5, 58, 22, 6); g.fill(); g.fillStyle = '#ffc24a'; g.font = '800 16px monospace'; g.textBaseline = 'middle'; g.fillText('#' + (i === HI ? '1204' : String((i * 11 + 7) % 2000).padStart(4, '0')), x + 9, y + 17); } const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 8; return x; }, [photo]);
  const card = useMemo(() => cardTex(), []), aMix = useMemo(() => new THREE.InstancedBufferAttribute(new Float32Array(COUNT), 1), []), aCell = useMemo(() => { const a = new Float32Array(COUNT * 2); for (let i = 0; i < COUNT; i++) { const v = i === HI ? 0 : 1 + ((i * 5 + 3) % 7); a[i * 2] = v % 4; a[i * 2 + 1] = 1 - Math.floor(v / 4); } return new THREE.InstancedBufferAttribute(a, 2); }, []);
  const mat = useMemo(() => { const m = new THREE.MeshStandardMaterial({ map: tileMap, roughness: 0.4, metalness: 0.15 }); m.onBeforeCompile = (sh) => { sh.uniforms.cardTex = { value: card };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uvOff; attribute float aMix; attribute vec2 aCell; varying float vMix; varying vec2 vCard; varying float vSide;').replace('#include <uv_vertex>', '#include <uv_vertex>\n vMix = aMix; vSide = 1.0 - step(0.5, abs(normal.y)); vCard = ((vec2(1.0) - uv) + aCell) * vec2(0.25, 0.5);\n#ifdef USE_MAP\n vMapUv = vec2(uv.x, uv.y) * vec2(1.0 / ' + N.toFixed(1) + ', 1.0 / ' + NZ.toFixed(1) + ') + uvOff;\n#endif');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D cardTex; varying float vMix; varying vec2 vCard; varying float vSide;').replace('#include <map_fragment>', 'vec4 ph = mix(texture2D(map, vMapUv), vec4(0.40, 0.23, 0.06, 1.0), vSide); vec4 cd = texture2D(cardTex, vCard); diffuseColor *= mix(ph, cd, vMix);'); }; return m; }, [tileMap, card]);
  const tex = useMemo(() => NUMS.map((n) => numTex(n)), []), pi = useMemo(() => new Map(NUMS.map((n, q) => [n * 3 % COUNT, q])), []);
  const rnd = useMemo(() => { let a = 987654321; const R = () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let q = Math.imul(a ^ (a >>> 15), 1 | a); q = (q + Math.imul(q ^ (q >>> 7), 61 | q)) ^ q; return ((q ^ (q >>> 14)) >>> 0) / 4294967296; }; return Array.from({ length: COUNT }, () => [R(), R(), R(), R(), R(), R()]); }, []);
  useLayoutEffect(() => {
    const m = ref.current!, o = new THREE.Object3D(), col = new THREE.Color(), u2 = sm((t - 1.9) / 0.9);
    for (let i = 0; i < COUNT; i++) {
      const ix = i % N, iy = Math.floor(i / N), x0 = (ix - (N - 1) / 2) * S, z0 = (iy - (NZ - 1) / 2) * SR, [h1, h2, h3, h4, h5, h6] = rnd[i];
      const r = Math.hypot(x0, z0) / (SZ * 0.55), t0 = 0.9 + r * 0.6 + h1 * 0.2, tau = Math.max(0, t - t0);
      const vy = 2.2 + h2 * 3.2 * (1.15 - Math.min(1, r)), ang = Math.atan2(z0, x0) + (h3 - 0.5) * 1.0, vh = 0.6 + h4 * 1.6;
      let px = x0 + Math.cos(ang) * vh * tau, pz = z0 + Math.sin(ang) * vh * tau, py = Math.max(0.03, 0.03 + vy * tau - 0.5 * G * tau * tau);     // flying, no landing
      let rx = (h2 - 0.5) * 7 * tau, ry = (h3 - 0.5) * 7 * tau, rz = (h5 - 0.5) * 7 * tau;
      const u = sm(tau / 0.55), hz = i === HI ? sm((t - 2.6) / 0.5) : 0; let sx = lerp(S * lerp(0.995, 0.93, u), 0.27, hz), sy = lerp(0.045, 0.014, hz), sz = lerp(SR * lerp(0.995, 0.93, u), 0.17, hz); aMix.setX(i, hz);
      col.set(1, 1, 1); if (u > 0) col.lerp(AMBER[Math.floor(h6 * 4) % 4], u * 0.1);
      if (u2 > 0) {   // the pieces spread out and float everywhere (no ring), drifting slowly
        const hero = i === HI, dt = t - 1.9, cx = hero ? HERO[0] : (h1 - 0.5) * 5.4 + (h5 - 0.5) * 1.5 * dt + Math.sin(t * 2.1 + i) * 0.16, cy = hero ? HERO[1] : RY + (h4 - 0.5) * 8.4 + (h6 - 0.3) * 1.3 * dt + Math.cos(t * 1.7 + i * 1.3) * 0.16, cz = hero ? HERO[2] : (h3 - 0.5) * 5.0 + (h2 - 0.5) * 1.0 * dt;   /* they keep drifting and tumbling in the slow motion: never frozen (Harsh 29 Nov) */
        px = lerp(px, cx, u2); py = lerp(py, cy, u2); pz = lerp(pz, cz, u2); rx = lerp(rx, Math.PI / 2 + (h2 - 0.5) * 1.4 + t * (h5 - 0.5) * 1.5, u2); ry = lerp(ry, (h3 - 0.5) * 1.4 + t * (h6 - 0.5) * 1.5, u2); rz = lerp(rz, h1 * 6.28 + t * (h4 - 0.5) * 2.0, u2);
        if (hero) { rx = lerp(rx, Math.PI / 2, u2) * 1 + 0; rx = Math.PI / 2 * u2 + rx * 0; ry = Math.PI; rz = 0; }   // the card the camera flies to faces us, upright
      }
      if (i === HI && t > 3.3) { sx *= 0.001; sy *= 0.001; sz *= 0.001; }   // the big gold card takes its place
      o.position.set(px, py, pz); o.rotation.set(rx, ry, rz); o.scale.set(sx, sy, sz); o.updateMatrix(); m.setMatrixAt(i, o.matrix); m.setColorAt(i, col);
    }
    aMix.needsUpdate = true; m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true;
  }, [t, rnd, pi]);
  return <><instancedMesh ref={ref} args={[undefined, undefined, COUNT]}><boxGeometry args={[1, 1, 1]}><primitive object={uvOff} attach="attributes-uvOff" /><primitive object={aMix} attach="attributes-aMix" /><primitive object={aCell} attach="attributes-aCell" /></boxGeometry><primitive object={mat} attach="material" /></instancedMesh></>;
};

/* the picked packet, big and GOLD, with its details appearing as the narration names them (to, from, piece), text colours chosen for the gold */
const GoldCard: React.FC<{ T: number }> = ({ T }) => { const inn = sm((T - 3.85) / 0.5); if (inn <= 0) return null;
  const FONT = 'Manrope, "Helvetica Neue", Arial, sans-serif', MONO = '"IBM Plex Mono", "DejaVu Sans Mono", monospace', bob = Math.sin(T * 1.6) * 8, k = 0.3 + 0.7 * inn;
  const rows: [string, string, string, string, string, number][] = [['TO', 'where it goes', '86.14.203.57', 'London', '#a8321e', 5.25], ['FROM', 'where it came from', '49.37.118.202', 'Hyderabad', '#1f5c9a', 6.3], ['PIECE', 'its place in the photo', '1,204 of 2,000', '1,500 bytes', '#5a3a08', 7.4]];
  const stamp = sm((T - 7.9) / 0.25), bar = sm((T - 7.5) / 0.4);   // 29 Nov: the ENCRYPTED stamp lands 0.7 s earlier, so it is clearly seen before the scene ends
  return <AbsoluteFill><div style={{ position: 'absolute', inset: 0, background: 'rgba(3,4,16,.42)', opacity: inn }} />
    <svg width={1080} height={1920} style={{ position: 'absolute', filter: 'drop-shadow(0 26px 40px rgba(0,0,0,.6)) drop-shadow(0 0 44px rgba(255,190,70,.45))' }}>
      <defs><linearGradient id="gcB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fbd676" /><stop offset="0.55" stopColor="#f0b440" /><stop offset="1" stopColor="#dc9a26" /></linearGradient>
        <linearGradient id="gcF" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff2c0" /><stop offset="0.4" stopColor="#f7c450" /><stop offset="0.7" stopColor="#a8680f" /><stop offset="1" stopColor="#ffd97a" /></linearGradient>
        <linearGradient id="gcH" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3a2408" /><stop offset="1" stopColor="#1e1203" /></linearGradient></defs>
      <g transform={`translate(540 ${890 + bob}) rotate(${-2 + Math.sin(T * 1.1) * 0.8}) scale(${k})`} opacity={Math.min(1, inn * 1.6)}>
        <rect x={-440} y={-300} width={880} height={600} rx={44} fill="url(#gcF)" /><rect x={-428} y={-288} width={856} height={576} rx={36} fill="url(#gcB)" />
        <path d="M -428 -252 a 36 36 0 0 1 36 -36 h 784 a 36 36 0 0 1 36 36 v 74 h -856 z" fill="url(#gcH)" /><rect x={-428} y={-180} width={856} height={6} fill="#fff0b8" opacity={0.7} />
        <rect x={-396} y={-262} width={52} height={40} rx={9} fill="#f7c450" /><text x={-326} y={-226} fontFamily={FONT} fontWeight={900} fontSize={46} fill="#ffd98a" letterSpacing={6}>PACKET</text><text x={396} y={-224} textAnchor="end" fontFamily={MONO} fontWeight={700} fontSize={52} fill="#fff3d0">#1204</text>
        {rows.map(([lab, sub, val, chip, col, at], r) => { const o = sm((T - at) / 0.3), y = -150 + r * 112; return <g key={lab}>
          {r < 2 && <line x1={-396} y1={y + 106} x2={396} y2={y + 106} stroke="#8a5a12" strokeOpacity={0.45} strokeWidth={2} strokeDasharray="5 6" />}
          <g opacity={o} transform={`translate(${(1 - o) * -30} ${y})`}><rect x={-396} y={22} width={62} height={62} rx={14} fill={col} /><text x={-365} y={66} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={36} fill="#fff3d0">{['→', '←', '#'][r]}</text>
            <text x={-312} y={36} fontFamily={FONT} fontWeight={900} fontSize={25} fill={col} letterSpacing={2}>{lab}</text><text x={-312 + lab.length * 21 + 12} y={36} fontFamily={FONT} fontWeight={700} fontSize={23} fill="#5a3d10">{sub}</text>
            <text x={-312} y={84} fontFamily={MONO} fontWeight={700} fontSize={47} fill="#231405">{val}</text>
            <rect x={396 - 228} y={28} width={228} height={56} rx={28} fill={col} /><text x={396 - 114} y={66} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={r === 2 ? 29 : 31} fill="#fff3d0">{chip}</text></g></g>; })}
        <rect x={-396} y={196} width={792} height={14} rx={7} fill="#8a5a12" opacity={0.35} /><rect x={-396} y={196} width={792 * 0.602 * bar} height={14} rx={7} fill="#231405" />
        <g opacity={bar}>{Array.from({ length: 40 }).map((_, q) => <rect key={q} x={-396 + q * 10.4} y={226} width={q % 3 ? 3.5 : 7} height={44} fill="#231405" />)}</g>
        <g opacity={stamp} transform={`translate(262 248) scale(${1.5 - 0.5 * stamp})`}><rect x={-134} y={-28} width={268} height={56} rx={12} fill="#1f7a4c" stroke="#0f4a2c" strokeWidth={3} /><text x={0} y={11} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={30} fill="#f4fff8" letterSpacing={2}>🔒 ENCRYPTED</text></g>
      </g></svg></AbsoluteFill>; };
export const PhotoShatter3D: React.FC = () => {
  const f = useCurrentFrame(), T = f / 30, t = warp(T);
  return (<AbsoluteFill style={{ background: '#04061a' }}>
    <ThreeCanvas width={1080} height={1920} gl={{ antialias: true }} camera={{ fov: 42, near: 0.1, far: 120 }}>
      <color attach="background" args={['#04061a']} /><fog attach="fog" args={['#04061a', 12, 30]} /><Cam t={t} T={T} />
      <ambientLight intensity={0.85} /><directionalLight position={[3, 7, 6]} intensity={1.9} color="#fff1d8" /><directionalLight position={[-6, 3, -4]} intensity={0.6} color="#7f96ff" /><pointLight position={[0, 2.5, 1.5]} intensity={14} color="#ffb454" distance={9} />
      <mesh rotation-x={-Math.PI / 2}><planeGeometry args={[60, 60]} /><meshStandardMaterial color="#05071c" roughness={0.9} metalness={0.05} /></mesh>
      <Tiles t={t} />
      <EffectComposer><Bloom intensity={0.3} luminanceThreshold={0.9} luminanceSmoothing={0.2} mipmapBlur /><Vignette eskil={false} offset={0.25} darkness={0.7} /></EffectComposer>
    </ThreeCanvas>
    <GoldCard T={T} />
  </AbsoluteFill>);
};
