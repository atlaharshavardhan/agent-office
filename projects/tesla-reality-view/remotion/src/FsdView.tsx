import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig, interpolate, Easing } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
const BODY = new RoundedBoxGeometry(1.9, 0.72, 4.6, 4, 0.34);
const CABIN = new RoundedBoxGeometry(1.58, 0.52, 2.5, 4, 0.24);

// World units = metres. Ego car stays at z=0; the world scrolls toward +z.
const SPEED = 11; // m/s
const LANE = 3.6;
const EGO_X = LANE / 2; // right-centre lane
const GRAY = "#c6c9cd";
const RED_EDGE = "#ff5a5a";

const Car: React.FC<{ x: number; z: number; color?: string; glass?: string; scale?: number; rot?: number }> = ({
  x, z, color = GRAY, glass = "#a9aeb4", scale = 1, rot = 0,
}) => (
  <group position={[x, 0, z]} rotation={[0, rot, 0]} scale={scale}>
    <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <planeGeometry args={[2.3, 5.0]} />
      <meshBasicMaterial color="#000000" transparent opacity={0.08} />
    </mesh>
    <mesh position={[0, 0.5, 0]} geometry={BODY}>
      <meshStandardMaterial color={color} roughness={0.35} metalness={0.05} />
    </mesh>
    <mesh position={[0, 1.02, 0.25]} geometry={CABIN}>
      <meshStandardMaterial color={glass} roughness={0.15} metalness={0.25} />
    </mesh>
    <mesh position={[0, 0.7, 2.31]}>
      <boxGeometry args={[1.5, 0.12, 0.04]} />
      <meshStandardMaterial color="#ff3030" emissive="#ff2020" emissiveIntensity={0.6} />
    </mesh>
  </group>
);

const EgoCar: React.FC = () => (
  <group position={[EGO_X, 0, 0]}>
    <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <planeGeometry args={[2.4, 5.2]} />
      <meshBasicMaterial color="#000000" transparent opacity={0.2} />
    </mesh>
    <mesh position={[0, 0.5, 0]} geometry={BODY}>
      <meshStandardMaterial color="#c0141d" roughness={0.28} metalness={0.3} />
    </mesh>
    <mesh position={[0, 1.02, 0.15]} geometry={CABIN}>
      <meshStandardMaterial color="#1a1d21" roughness={0.08} metalness={0.6} />
    </mesh>
    <mesh position={[0, 0.72, 2.36]}>
      <boxGeometry args={[1.7, 0.1, 0.04]} />
      <meshStandardMaterial color="#ff4040" emissive="#ff1010" emissiveIntensity={1.2} />
    </mesh>
  </group>
);

const TrafficLight: React.FC<{ x: number; z: number; green?: boolean }> = ({ x, z, green = true }) => (
  <group position={[x, 0, z]}>
    <mesh position={[0, 1.6, 0]}>
      <cylinderGeometry args={[0.07, 0.07, 3.2, 8]} />
      <meshStandardMaterial color="#8e9399" />
    </mesh>
    <mesh position={[0, 3.6, 0]}>
      <boxGeometry args={[0.55, 1.4, 0.45]} />
      <meshStandardMaterial color="#9da2a8" />
    </mesh>
    {[0.42, 0, -0.42].map((dy, i) => {
      const on = green ? i === 2 : i === 0;
      const c = i === 0 ? "#ff3b3b" : i === 1 ? "#ffcc33" : "#2bff6a";
      return (
        <mesh key={i} position={[0, 3.6 + dy, 0.24]}>
          <sphereGeometry args={[0.16, 12, 12]} />
          <meshStandardMaterial color={on ? c : "#5d6166"} emissive={on ? c : "#000"} emissiveIntensity={on ? 2.2 : 0} />
        </mesh>
      );
    })}
  </group>
);

const Strip: React.FC<{ x: number; z: number; w: number; l: number; color: string; opacity?: number; emissive?: boolean; rotY?: number; y?: number }> = ({
  x, z, w, l, color, opacity = 1, emissive = false, rotY = 0, y = 0.01,
}) => (
  <mesh position={[x, y, z]} rotation={[-Math.PI / 2, 0, rotY]}>
    <planeGeometry args={[w, l]} />
    {emissive ? (
      <meshBasicMaterial color={color} transparent opacity={opacity} />
    ) : (
      <meshStandardMaterial color={color} transparent opacity={opacity} />
    )}
  </mesh>
);

export const FsdView: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  const travel = SPEED * t; // metres the ego car has moved
  const wrap = (z: number, period: number) => ((z + travel) % period + period) % period;

  const interZ = -62 + travel; // intersection centre moves toward the car

  // Lane dashes (repeat every 12 m)
  const dashes = useMemo(() => Array.from({ length: 16 }, (_, i) => i), []);
  const laneXs = [-LANE, 0, LANE];

  // Camera: chase cam, slowly rising a touch
  const camY = interpolate(t, [0, 4], [10.5, 11.5], { easing: Easing.inOut(Easing.ease), extrapolateRight: "clamp" });
  const camZ = interpolate(t, [0, 4], [14, 13], { easing: Easing.inOut(Easing.ease), extrapolateRight: "clamp" });

  // Other traffic (z relative to ego, plus own relative speeds)
  const lead = { x: EGO_X, z: -15 + Math.sin(t * 0.8) * 0.6 };
  const cars = [
    { x: -EGO_X, z: -9 - 3 * t },            // left lane, slightly faster
    { x: -EGO_X - LANE, z: 4 + 6 * t, rot: Math.PI }, // oncoming
    { x: -EGO_X - LANE, z: -30 + 14 * t, rot: Math.PI },
    { x: EGO_X + LANE, z: 6 - 1.5 * t },      // right lane alongside
    { x: EGO_X + LANE, z: -26 + travel * 0 - 2 * t },
  ];
  // Cross traffic waiting at the intersection
  const cross = [
    { x: -14, z: interZ - 3, rot: Math.PI / 2 },
    { x: -20, z: interZ - 3, rot: Math.PI / 2 },
    { x: 14, z: interZ + 3, rot: -Math.PI / 2 },
  ];

  const pathPulse = 0.55 + 0.15 * Math.sin(t * 4);

  return (
    <div style={{ width, height, background: "#eceef1" }}>
      <ThreeCanvas
        width={width}
        height={height}
        camera={{ fov: 42, position: [EGO_X, camY, camZ], near: 0.1, far: 400 }}
        onCreated={({ camera }) => camera.lookAt(EGO_X - 0.4, 0, -7)}
      >
        <CameraRig y={camY} z={camZ} />
        <color attach="background" args={["#eceef1"]} />
        <fog attach="fog" args={["#eceef1", 35, 120]} />
        <hemisphereLight args={["#ffffff", "#c8ccd1", 1.6]} />
        <directionalLight position={[8, 20, 10]} intensity={1.4} />

        {/* ground */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -60]}>
          <planeGeometry args={[400, 400]} />
          <meshStandardMaterial color="#e8eaed" />
        </mesh>
        {/* road surface */}
        <Strip x={0} z={-60} w={LANE * 4} l={300} color="#f3f4f6" />
        {/* cross road */}
        <Strip x={0} z={interZ} w={300} l={LANE * 4} color="#f3f4f6" y={0.02} />

        {/* lane dashes */}
        {laneXs.map((lx) =>
          dashes.map((i) => {
            const z = -i * 12 + wrap(0, 12);
            if (z < interZ + LANE * 2 + 2 && z > interZ - LANE * 2 - 2) return null;
            return <Strip key={`${lx}-${i}`} x={lx} z={z} w={0.18} l={4} color={lx === 0 ? "#e7c64a" : "#b8bcc1"} y={0.04} />;
          })
        )}
        {/* red road edges (stop before the intersection, continue after) */}
        {[-LANE * 2, LANE * 2].map((ex) => (
          <React.Fragment key={ex}>
            <Strip x={ex} z={(interZ + LANE * 2 + 1 + 30) / 2} w={0.3} l={Math.max(0.01, 30 - (interZ + LANE * 2 + 1))} color={RED_EDGE} emissive opacity={0.85} y={0.05} />
            <Strip x={ex} z={interZ - LANE * 2 - 1 - 60} w={0.3} l={120} color={RED_EDGE} emissive opacity={0.85} y={0.05} />
          </React.Fragment>
        ))}
        {[-1, 1].map((s) => (
          <React.Fragment key={s}>
            <Strip x={s * 80} z={interZ - LANE * 2 - 0.3} w={150} l={0.3} color={RED_EDGE} emissive opacity={0.8} y={0.05} />
            <Strip x={s * 80} z={interZ + LANE * 2 + 0.3} w={150} l={0.3} color={RED_EDGE} emissive opacity={0.8} y={0.05} />
          </React.Fragment>
        ))}
        {/* crosswalk + stop line */}
        {Array.from({ length: 10 }, (_, i) => (
          <Strip key={`cw${i}`} x={-6.3 + i * 1.4} z={interZ + LANE * 2 + 2.4} w={0.7} l={2.6} color="#cdd0d4" y={0.04} />
        ))}

        {/* blue planned path in ego lane */}
        <Strip x={EGO_X} z={-27} w={0.55} l={14} color="#3d4dff" emissive opacity={pathPulse} y={0.06} />
        <Strip x={EGO_X} z={-42} w={0.45} l={16} color="#3d4dff" emissive opacity={pathPulse * 0.45} y={0.06} />
        {/* dotted follow line to lead car */}
        {Array.from({ length: 9 }, (_, i) => (
          <mesh key={`dot${i}`} position={[EGO_X, 0.05, -3.2 - i * 1.15]}>
            <sphereGeometry args={[0.09, 8, 8]} />
            <meshBasicMaterial color="#1f7a7a" />
          </mesh>
        ))}

        {/* traffic lights at the intersection */}
        <TrafficLight x={LANE * 2 + 0.8} z={interZ + LANE * 2 + 1} />
        <TrafficLight x={-LANE * 2 - 0.8} z={interZ + LANE * 2 + 1} />
        <TrafficLight x={0.6} z={interZ - LANE * 2 - 1} />
        <TrafficLight x={LANE * 2 + 0.8} z={interZ - LANE * 2 - 1} green={false} />

        {/* pedestrian waiting at the corner */}
        <group position={[LANE * 2 + 2.2, 0, interZ + LANE * 2 + 3.5]}>
          <mesh position={[0, 0.85, 0]}><cylinderGeometry args={[0.22, 0.22, 1.3, 10]} /><meshStandardMaterial color="#a6abb1" /></mesh>
          <mesh position={[0, 1.7, 0]}><sphereGeometry args={[0.2, 12, 12]} /><meshStandardMaterial color="#a6abb1" /></mesh>
        </group>

        <Car x={lead.x} z={lead.z} color="#6d7279" glass="#4a4f55" />
        {cars.map((c, i) => <Car key={i} x={c.x} z={c.z} rot={c.rot ?? 0} />)}
        {cross.map((c, i) => <Car key={`x${i}`} x={c.x} z={c.z} rot={c.rot} />)}
        <EgoCar />
      </ThreeCanvas>
    </div>
  );
};

const CameraRig: React.FC<{ y: number; z: number }> = ({ y, z }) => {
  // keeps the chase camera locked behind the ego car every frame
  const { camera } = useThree();
  camera.position.set(EGO_X, y, z);
  camera.lookAt(new THREE.Vector3(EGO_X - 0.4, 0, -7));
  return null;
};
