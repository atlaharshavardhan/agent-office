import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig, interpolate, Easing, staticFile, delayRender, continueRender } from "remotion";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { ThreeCanvas } from "@remotion/three";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";

// Car-screen visualisation in the style of a real in-car driving view:
// soft white world fading into fog, smooth matte grey cars, dark ego car, solid blue planned path.
const SPEED = 9; // m/s
const LANE = 3.6;
const EGO_X = LANE / 2;
const BG = "#0e0f12";

// ---- smooth lofted car body (x = forward, y = up, z = side), glasshouse tinted via vertex colours ----
type Keys = [number, number][];
const interp = (k: Keys, s: number) => {
  if (s <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) if (s <= k[i][0]) { const a = k[i - 1], b = k[i], t = (s - a[0]) / (b[0] - a[0]), e = t * t * (3 - 2 * t); return a[1] + (b[1] - a[1]) * e; }
  return k[k.length - 1][1];
};
type CarSpec = { L: number; top: Keys; half: Keys; belt: number; glass: [number, number]; bottom: number; taper: number };
const FASTBACK: CarSpec = {
  L: 4.7, bottom: 0.3, belt: 0.98, glass: [0.2, 0.74], taper: 0.36,
  top: [[0, 0.8], [0.05, 0.95], [0.18, 1.02], [0.3, 1.2], [0.45, 1.41], [0.56, 1.43], [0.66, 1.2], [0.74, 0.96], [0.9, 0.84], [0.97, 0.72], [1, 0.6]],
  half: [[0, 0.72], [0.06, 0.9], [0.2, 0.97], [0.5, 0.93], [0.78, 0.97], [0.92, 0.9], [1, 0.62]],
};
const SUVSPEC: CarSpec = {
  L: 4.9, bottom: 0.38, belt: 1.15, glass: [0.12, 0.72], taper: 0.22,
  top: [[0, 1.1], [0.04, 1.6], [0.1, 1.78], [0.5, 1.82], [0.66, 1.72], [0.76, 1.22], [0.92, 1.08], [1, 0.85]],
  half: [[0, 0.8], [0.05, 0.97], [0.5, 0.98], [0.93, 0.95], [1, 0.7]],
};
const mkCar = (c: CarSpec, body: string, glass: string) => {
  const S = 56, M = 40, pos: number[] = [], col: number[] = [], idx: number[] = [];
  const cb = new THREE.Color(body), cg = new THREE.Color(glass);
  for (let i = 0; i <= S; i++) {
    const s = i / S, x = -c.L / 2 + s * c.L;
    const end = Math.pow(Math.max(0, 1 - Math.pow(2 * s - 1, 12)), 0.18);
    const top = interp(c.top, s), bot = c.bottom + 0.12 * Math.pow(2 * s - 1, 6), yc = (top + bot) / 2, hh = ((top - bot) / 2) * end, hw = interp(c.half, s) * end;
    for (let j = 0; j < M; j++) {
      const a = (j / M) * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a);
      const y = yc + hh * Math.sign(sa) * Math.pow(Math.abs(sa), 0.45);
      let z = hw * Math.sign(ca) * Math.pow(Math.abs(ca), 0.4);
      z *= 1 - c.taper * Math.max(0, Math.min(1, (y - c.belt + 0.05) / Math.max(0.2, top - c.belt)));
      pos.push(x, y, z);
      const isGlass = y > c.belt && s > c.glass[0] && s < c.glass[1];
      const cc = isGlass ? cg : cb; col.push(cc.r, cc.g, cc.b);
    }
  }
  for (let i = 0; i < S; i++) for (let j = 0; j < M; j++) {
    const a = i * M + j, b = i * M + ((j + 1) % M), cc = (i + 1) * M + j, d = (i + 1) * M + ((j + 1) % M);
    idx.push(a, cc, b, b, cc, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx); g.computeVertexNormals();
  return g;
};
const GREY_CAR = mkCar(FASTBACK, "#b9bcc1", "#6e737a");
const GREY_SUV = mkCar(SUVSPEC, "#b4b7bc", "#6a6f76");
const EGO_CAR = mkCar(FASTBACK, "#3a3f47", "#0e1013");

// ---- real car mesh (generated from the hero car), normalised to 4.7 m long, nose toward -z ----
const CAR_FLIP = Math.PI; // extra yaw if the mesh comes out backwards
let carProm: Promise<THREE.Object3D> | null = null;
const loadCar = () => carProm ?? (carProm = new Promise<THREE.Object3D>((res, rej) => new GLTFLoader().load(staticFile("car.glb"), (g) => {
  const root = g.scene; root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root), size = new THREE.Vector3(), c = new THREE.Vector3();
  box.getSize(size); box.getCenter(c);
  const wrap = new THREE.Group(), inner = new THREE.Group();
  inner.add(root); root.position.sub(c);
  const longX = size.x > size.z; const len = Math.max(size.x, size.z);
  inner.rotation.y = (longX ? Math.PI / 2 : 0) + CAR_FLIP;
  const k = 4.7 / len; wrap.scale.setScalar(k); inner.position.y = size.y / 2;
  wrap.add(inner); res(wrap);
}, undefined, rej)));
export const useCar = () => {
  const [obj, setObj] = React.useState<THREE.Object3D | null>(null);
  const [h] = React.useState(() => delayRender("car.glb"));
  React.useEffect(() => { loadCar().then((o) => { setObj(o); continueRender(h); }); }, [h]);
  return obj;
};
const CarMesh: React.FC<{ car: THREE.Object3D; mat: THREE.Material; sx?: number }> = ({ car, mat, sx = 1 }) => {
  const o = React.useMemo(() => { const cl = car.clone(true); cl.traverse((m) => { if ((m as THREE.Mesh).isMesh) (m as THREE.Mesh).material = mat; }); return cl; }, [car, mat]);
  return <primitive object={o} />;
};
const MAT_GREY = new THREE.MeshStandardMaterial({ color: "#8f949b", roughness: 0.42, metalness: 0.08 });
const MAT_EGO = new THREE.MeshPhysicalMaterial({ color: "#16181c", roughness: 0.28, metalness: 0.3, clearcoat: 1, clearcoatRoughness: 0.15 });

let shadowTex: THREE.Texture | null = null;
const getShadow = () => {
  if (shadowTex) return shadowTex;
  const c = document.createElement("canvas"); c.width = 128; c.height = 256;
  const x = c.getContext("2d")!;
  const g = x.createRadialGradient(64, 128, 10, 64, 128, 120);
  g.addColorStop(0, "rgba(0,0,0,0.55)"); g.addColorStop(0.55, "rgba(0,0,0,0.25)"); g.addColorStop(1, "rgba(0,0,0,0)");
  x.fillStyle = g; x.fillRect(0, 0, 128, 256);
  shadowTex = new THREE.CanvasTexture(c);
  return shadowTex;
};
let glowTex: THREE.Texture | null = null;
const getGlow = () => {
  if (glowTex) return glowTex;
  const c = document.createElement("canvas"); c.width = 128; c.height = 256;
  const x = c.getContext("2d")!;
  const g = x.createRadialGradient(64, 128, 8, 64, 128, 124);
  g.addColorStop(0, "rgba(70,140,255,0.95)"); g.addColorStop(0.45, "rgba(40,110,255,0.45)"); g.addColorStop(1, "rgba(20,80,255,0)");
  x.fillStyle = g; x.fillRect(0, 0, 128, 256);
  glowTex = new THREE.CanvasTexture(c);
  return glowTex;
};
const Shadow: React.FC<{ w: number; l: number; o?: number }> = ({ w, l, o = 1 }) => (
  <mesh position={[0, 0.03, 0]} rotation={[-Math.PI / 2, 0, 0]}>
    <planeGeometry args={[w, l]} />
    <meshBasicMaterial map={getShadow()} transparent opacity={o} depthWrite={false} />
  </mesh>
);
const Wheels: React.FC<{ L: number; hw: number; r?: number }> = ({ L, hw, r = 0.34 }) => (
  <>{[-1, 1].map((sx) => [-1, 1].map((sz) => (
    <mesh key={`${sx}${sz}`} position={[sz * hw, r, -sx * L * 0.3]} rotation={[0, 0, Math.PI / 2]}>
      <cylinderGeometry args={[r, r, 0.26, 24]} />
      <meshStandardMaterial color="#2c2f34" roughness={0.8} />
    </mesh>
  )))}</>
);
// rear light bar: two sweeping tail lights joined by a thin strip, like the hero car
const TailLights: React.FC<{ z: number; y: number; hw: number; glow?: boolean }> = ({ z, y, hw, glow }) => (
  <group position={[0, y, z]}>
    {[-1, 1].map((s) => (
      <mesh key={s} position={[s * hw * 0.62, 0, 0]} rotation={[0, 0, -s * 0.12]}>
        <boxGeometry args={[hw * 0.62, 0.07, 0.04]} />
        <meshBasicMaterial color="#ff3434" />
      </mesh>
    ))}
    <mesh><boxGeometry args={[hw * 0.7, 0.025, 0.04]} /><meshBasicMaterial color="#ff5a5a" /></mesh>
    
  </group>
);

const Vehicle: React.FC<{ x: number; z: number; rot?: number; kind?: "sedan" | "suv"; color?: string; car: THREE.Object3D | null }> = ({ x, z, rot = 0, kind = "sedan", car }) => {
  const suv = kind === "suv", L = suv ? 4.9 : 4.7;
  return (
    <group position={[x, 0, z]} rotation={[0, rot, 0]}>
      <Shadow w={3.0} l={L + 1.6} o={0.85} />
      {car ? <group scale={suv ? [1.06, 1.18, 1.04] : [1, 1, 1]}><CarMesh car={car} mat={MAT_GREY} /></group> : null}
      <TailLights z={suv ? 2.42 : 2.33} y={suv ? 0.98 : 0.86} hw={0.82} />

    </group>
  );
};

const EgoCar: React.FC<{ car: THREE.Object3D | null }> = ({ car }) => (
  <group position={[EGO_X, 0, 0]}>
    <mesh position={[0, 0.035, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <planeGeometry args={[3.8, 7.6]} />
      <meshBasicMaterial map={getGlow()} transparent opacity={0.8} depthWrite={false} blending={THREE.AdditiveBlending} />
    </mesh>
    {car && <CarMesh car={car} mat={MAT_EGO} />}
    <TailLights z={2.33} y={0.86} hw={0.82} glow />
  </group>
);

const TrafficLight: React.FC<{ x: number; z: number; state: "red" | "green" }> = ({ x, z, state }) => (
  <group position={[x, 0, z]}>
    <mesh position={[0, 2.0, 0]}><cylinderGeometry args={[0.09, 0.09, 4, 10]} /><meshStandardMaterial color="#3b3e44" roughness={0.6} /></mesh>
    <mesh position={[0, 4.4, 0]}><boxGeometry args={[0.55, 1.45, 0.45]} /><meshStandardMaterial color="#26282c" roughness={0.6} /></mesh>
    {(["red", "amber", "green"] as const).map((c, i) => {
      const on = c === state, col = c === "red" ? "#ff3b3b" : c === "amber" ? "#ffc23b" : "#2bdc6a";
      return <mesh key={c} position={[0, 4.85 - i * 0.45, 0.24]}><sphereGeometry args={[0.15, 14, 14]} /><meshBasicMaterial color={on ? col : "#2e3034"} /></mesh>;
    })}
  </group>
);

// walking person: smooth grey mannequin (shaped torso, neck, head, jointed limbs, feet); local forward = +z
const PM = new THREE.MeshStandardMaterial({ color: "#c2c6cc", roughness: 0.6, metalness: 0.02, emissive: "#25272c" });
const TORSO = (() => {
  const pr: [number, number][] = [[0.001, 0.86], [0.13, 0.875], [0.165, 0.93], [0.16, 1.0], [0.14, 1.08], [0.135, 1.14], [0.155, 1.25], [0.185, 1.36], [0.2, 1.43], [0.185, 1.48], [0.12, 1.515], [0.05, 1.53], [0.001, 1.535]];
  const g = new THREE.LatheGeometry(pr.map(([r, y]) => new THREE.Vector2(r, y)), 28);
  g.scale(1, 1, 0.6); g.computeVertexNormals(); return g;
})();
const Seg: React.FC<{ len: number; r1: number; r2: number; ang: number; children?: React.ReactNode }> = ({ len, r1, r2, ang, children }) => (
  <group rotation={[ang, 0, 0]}>
    <mesh material={PM}><sphereGeometry args={[r1, 14, 12]} /></mesh>
    <mesh position={[0, -len / 2, 0]} material={PM}><cylinderGeometry args={[r1, r2, len, 16]} /></mesh>
    <group position={[0, -len, 0]}>{children}</group>
  </group>
);
const Ped: React.FC<{ x: number; z: number; walk: number; heading: number; moving?: boolean; tone?: string }> = ({ x, z, walk, heading, moving = true }) => {
  const ph = walk * 7.4, amp = moving ? 0.42 : 0;
  const hipL = Math.sin(ph) * amp, hipR = -hipL;
  const knee = (p: number) => (moving ? 0.08 + 0.7 * Math.max(0, -Math.cos(p)) : 0.04);
  const armL = -Math.sin(ph) * amp * 0.8, armR = -armL;
  const bob = moving ? Math.abs(Math.cos(ph)) * 0.035 : 0;
  const leg = (sx: number, hip: number, kn: number) => (
    <group position={[sx * 0.09, 0.92, 0]}>
      <Seg len={0.43} r1={0.085} r2={0.062} ang={hip}>
        <Seg len={0.42} r1={0.06} r2={0.045} ang={kn}>
          <mesh position={[0, -0.03, 0.06]} material={PM}><boxGeometry args={[0.1, 0.07, 0.25]} /></mesh>
        </Seg>
      </Seg>
    </group>
  );
  const arm = (sx: number, sw: number) => (
    <group position={[sx * 0.205, 1.43, 0]} rotation={[0, 0, sx * 0.08]}>
      <Seg len={0.3} r1={0.052} r2={0.043} ang={sw}>
        <Seg len={0.26} r1={0.041} r2={0.034} ang={-0.22 - Math.max(0, -sw) * 0.5}>
          <mesh position={[0, -0.06, 0]} scale={[0.75, 1.2, 0.9]} material={PM}><sphereGeometry args={[0.05, 12, 10]} /></mesh>
        </Seg>
      </Seg>
    </group>
  );
  return (
    <group position={[x, 0, z]} rotation={[0, heading, 0]} scale={1.08}>
      <Shadow w={1.1} l={1.1} o={0.6} />
      <group position={[0, bob, 0]}>
        {leg(-1, hipL, knee(ph))}
        {leg(1, hipR, knee(ph + Math.PI))}
        <mesh geometry={TORSO} material={PM} />
        <mesh position={[0, 1.57, 0]} material={PM}><cylinderGeometry args={[0.048, 0.055, 0.1, 14]} /></mesh>
        <mesh position={[0, 1.69, 0.01]} scale={[0.86, 1.08, 0.98]} material={PM}><sphereGeometry args={[0.112, 20, 16]} /></mesh>
        {arm(-1, armL)}
        {arm(1, armR)}
      </group>
    </group>
  );
};

const Strip: React.FC<{ x: number; z: number; w: number; l: number; color: string; opacity?: number; y?: number }> = ({ x, z, w, l, color, opacity = 1, y = 0.01 }) => (
  <mesh position={[x, y, z]} rotation={[-Math.PI / 2, 0, 0]}>
    <planeGeometry args={[w, l]} />
    <meshBasicMaterial color={color} transparent={opacity < 1} opacity={opacity} />
  </mesh>
);

export const FsdView2: React.FC = () => {
  const frame = useCurrentFrame();
  const car = useCar();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  // ego eases down toward the stop line
  const TB = 2.5, TS = 5.2, dec = SPEED / (TS - TB);
  const tc = Math.min(t, TS);
  const travel = SPEED * tc - 0.5 * dec * Math.max(0, tc - TB) ** 2;
  const finalTravel = SPEED * TS - 0.5 * dec * (TS - TB) ** 2;
  const wrap = (period: number) => ((travel % period) + period) % period;
  const leadW = -finalTravel - 7.6; // lead car waits at the stop line
  const interZ = leadW - 2.3 - 1.2 - LANE * 2 - 3 + travel;
  const stopZ = interZ + LANE * 2 + 4.2;

  const camY = interpolate(t, [0, 5], [8.6, 9.4], { easing: Easing.inOut(Easing.ease), extrapolateRight: "clamp" });
  const camZ = interpolate(t, [0, 5], [15.5, 14.5], { easing: Easing.inOut(Easing.ease), extrapolateRight: "clamp" });

  const lead = leadW + travel;
  const cars: { x: number; z: number; rot?: number; kind?: "sedan" | "suv" }[] = [
    { x: -EGO_X, z: -8 - 2.2 * t, kind: "suv" },
    { x: -EGO_X, z: -22 - 1.5 * t },
    { x: -EGO_X - LANE, z: -6 + 15 * t, rot: Math.PI },
    { x: -EGO_X - LANE, z: -40 + 15 * t, rot: Math.PI, kind: "suv" },
    { x: EGO_X + LANE, z: 4 - 0.8 * t, kind: "suv" },
    { x: EGO_X + LANE, z: -12 - 0.6 * t },
    { x: -16 + 6 * t, z: interZ + 1.8, rot: -Math.PI / 2 },
    { x: 26 - 6 * t, z: interZ - 1.8, rot: Math.PI / 2, kind: "suv" },
  ];
  const dashes = useMemo(() => Array.from({ length: 14 }, (_, i) => i), []);
  const pathLen = Math.max(0.5, -(lead + 2.5) - 2.6);

  // UI numbers
  const speed = Math.round(Math.max(0, SPEED - dec * Math.max(0, t - TB)) * 3.6);

  return (
    <div style={{ width, height, background: BG, position: "relative", overflow: "hidden" }}>
      <ThreeCanvas width={width} height={height} camera={{ fov: 40, position: [EGO_X, camY, camZ], near: 0.1, far: 300 }}>
        <Rig y={camY} z={camZ} />
        <color attach="background" args={[BG]} />
        <fog attach="fog" args={[BG, 30, 95]} />
        <hemisphereLight args={["#d6dae2", "#1a1c20", 1.25]} />
        <directionalLight position={[-6, 18, 8]} intensity={1.3} />
        <directionalLight position={[10, 6, -10]} intensity={0.5} />

        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -60]}><planeGeometry args={[400, 400]} /><meshBasicMaterial color="#111215" /></mesh>
        <Strip x={-LANE / 2 + 0.0} z={-60} w={LANE * 4 + 1} l={300} color="#1d1f23" y={0.005} />
        <Strip x={0} z={interZ} w={300} l={LANE * 4} color="#1d1f23" y={0.008} />

        {/* lane dashes (white), double yellow centre, solid white edges */}
        {[-LANE * 2 + LANE / 2 * 0, LANE].map((lx) =>
          dashes.map((i) => {
            const z = -i * 10 + wrap(10) + 6;
            if (Math.abs(z - interZ) < LANE * 2 + 3) return null;
            return <Strip key={`${lx}-${i}`} x={lx} z={z} w={0.2} l={3.2} color="#d7d9dc" y={0.02} />;
          })
        )}
        {[-0.14, 0.14].map((d) => (
          <React.Fragment key={d}>
            <Strip x={d} z={(stopZ + 30) / 2} w={0.12} l={Math.max(0.1, 30 - stopZ)} color="#d9a92e" y={0.02} />
            <Strip x={d} z={interZ - LANE * 2 - 3 - 60} w={0.12} l={120} color="#d9a92e" y={0.02} />
          </React.Fragment>
        ))}
        {[-LANE * 2 - 0.5, LANE * 2 - 0.1].map((ex) => (
          <React.Fragment key={ex}>
            <Strip x={ex} z={(stopZ + 30) / 2} w={0.16} l={Math.max(0.1, 30 - stopZ)} color="#cfd1d4" y={0.02} />
            <Strip x={ex} z={interZ - LANE * 2 - 3 - 60} w={0.16} l={120} color="#cfd1d4" y={0.02} />
          </React.Fragment>
        ))}
        {/* stop line + crosswalk */}
        <Strip x={LANE} z={stopZ - 1.2} w={LANE * 2} l={0.45} color="#cfd1d4" y={0.025} />
        {Array.from({ length: 12 }, (_, i) => <Strip key={`cw${i}`} x={-7.3 + i * 1.3} z={stopZ - 3.4} w={0.65} l={2.8} color="#cfd1d4" y={0.025} />)}

        {/* blue planned path: solid ribbon from the ego car to the stop line */}
        <Strip x={EGO_X} z={-2.6 - pathLen / 2} w={1.9} l={pathLen} color="#1f5cff" opacity={0.28} y={0.03} />
        {Array.from({ length: 40 }, (_, i) => {
          const z = -3.4 - i * 1.5 + wrap(1.5);
          if (z > -2.9 || z < -2.6 - pathLen + 0.6) return null;
          return (
            <group key={`ch${i}`} position={[EGO_X, 0.04, z]}>
              {[-1, 1].map((sd) => (
                <mesh key={sd} position={[sd * 0.38, 0, 0.22]} rotation={[-Math.PI / 2, 0, -sd * 0.62]}>
                  <planeGeometry args={[0.95, 0.2]} />
                  <meshBasicMaterial color="#3d82ff" transparent opacity={0.95} />
                </mesh>
              ))}
            </group>
          );
        })}
        

        <TrafficLight x={LANE * 2 + 0.9} z={stopZ - 5.5} state="red" />
        <TrafficLight x={-LANE * 2 - 1.2} z={stopZ - 5.5} state="red" />
        <TrafficLight x={LANE * 2 + 0.9} z={interZ - LANE * 2 - 3} state="red" />

        {/* people: two crossing in front, others walking along the pavements */}
        <Ped x={LANE * 2 + 2.2 - Math.max(0, t - 0.6) * 1.35} z={stopZ - 3.0} walk={Math.max(0, t - 0.6)} moving={t > 0.6} heading={-Math.PI / 2} />
        <Ped x={-LANE * 2 - 1.6 + Math.max(0, t - 1.4) * 1.25} z={stopZ - 4.0} walk={Math.max(0, t - 1.4)} moving={t > 1.4} heading={Math.PI / 2} />
        <Ped x={LANE * 2 + 3.4} z={stopZ + 6 - t * 1.3} walk={t} heading={Math.PI} />
        <Ped x={LANE * 2 + 4.3} z={stopZ - 14 + t * 1.2} walk={t + 0.4} heading={0} />
        <Ped x={-LANE * 2 - 3.2} z={stopZ + 2 - t * 1.4} walk={t + 0.2} heading={Math.PI} />
        <Ped x={-LANE * 2 - 4.2} z={stopZ - 9 + t * 1.1} walk={t + 0.7} heading={0} />

        <Vehicle x={EGO_X} z={lead} kind="sedan" car={car} />
        {cars.map((c, i) => <Vehicle key={i} x={c.x} z={c.z} rot={c.rot ?? 0} kind={c.kind} car={car} />)}
        <EgoCar car={car} />
      </ThreeCanvas>
      {/* minimal screen UI */}
      <div style={{ position: "absolute", left: width * 0.035, top: height * 0.04, fontFamily: "Inter", color: "#eceef1" }}>
        <div style={{ fontSize: height * 0.035, fontWeight: 600, letterSpacing: height * 0.012, color: "#5d626a" }}>P R N <span style={{ color: "#ffffff" }}>D</span></div>
        <div style={{ fontSize: height * 0.12, fontWeight: 300, lineHeight: 1, marginTop: height * 0.012 }}>{speed}</div>
        <div style={{ fontSize: height * 0.028, fontWeight: 600, letterSpacing: 2, color: "#8b9096" }}>KM/H</div>
      </div>
      <div style={{ position: "absolute", left: width * 0.035 + height * 0.2, top: height * 0.075, width: height * 0.1, height: height * 0.1, borderRadius: "50%", background: "#fff", border: `${height * 0.012}px solid #e0353b`, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "Inter", fontWeight: 700, fontSize: height * 0.04, color: "#222" }}>50</div>
    </div>
  );
};

const Rig: React.FC<{ y: number; z: number }> = ({ y, z }) => {
  const { camera } = useThree();
  camera.position.set(EGO_X - 0.3, y, z);
  camera.lookAt(new THREE.Vector3(EGO_X - 0.6, 0, -16));
  return null;
};
