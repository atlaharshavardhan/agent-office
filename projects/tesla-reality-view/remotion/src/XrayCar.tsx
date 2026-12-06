import React from "react";
import { useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { useCar } from "./FsdView2";

// x-ray car: fresnel rim glow + faint edge lines, additive, on a transparent background (top-down still)
const xrayMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  uniforms: { col: { value: new THREE.Color("#5fd4ff") }, core: { value: new THREE.Color("#0a3a66") } },
  vertexShader: `varying vec3 vN; varying vec3 vV; void main(){ vec4 mv = modelViewMatrix*vec4(position,1.); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }`,
  fragmentShader: `uniform vec3 col; uniform vec3 core; varying vec3 vN; varying vec3 vV; void main(){ float f = 1.0 - abs(dot(normalize(vN), normalize(vV))); float rim = pow(f, 2.2); gl_FragColor = vec4(core*0.35 + col*rim*1.25, 0.25 + rim*0.75); }`,
});
const edgeMat = new THREE.LineBasicMaterial({ color: "#9ee9ff", transparent: true, opacity: 0.22, blending: THREE.AdditiveBlending, depthWrite: false });

const XCar: React.FC<{ car: THREE.Object3D }> = ({ car }) => {
  const o = React.useMemo(() => {
    const cl = car.clone(true);
    const add: [THREE.Object3D, THREE.LineSegments][] = [];
    cl.traverse((m) => { const me = m as THREE.Mesh; if (me.isMesh) { me.material = xrayMat; add.push([me, new THREE.LineSegments(new THREE.EdgesGeometry(me.geometry, 28), edgeMat)]); } });
    add.forEach(([p, l]) => p.add(l));
    return cl;
  }, [car]);
  return <primitive object={o} />;
};
const Cam: React.FC = () => { const { camera } = useThree(); camera.position.set(0, 14, 1.2); camera.lookAt(0, 0, 0.2); return null; };

export const XrayCar: React.FC = () => {
  const { width, height } = useVideoConfig();
  const car = useCar();
  return (
    <div style={{ width, height, background: "transparent" }}>
      <ThreeCanvas width={width} height={height} gl={{ alpha: true, premultipliedAlpha: false }} camera={{ fov: 22, position: [0, 14, 1.2], near: 0.1, far: 100 }}>
        <Cam />
        {car && <XCar car={car} />}
      </ThreeCanvas>
    </div>
  );
};
