// iPhone Duo fold clip: 2D Figma hands + phone (Figma node 1:74), real 3D hinge fold.
// Timeline (30 fps, 5 s): hold open -> both hands fold the right half shut on the hinge
// -> closed phone slides to centre -> hands turn it round to the cover screen. DuoUnfold plays it backwards.
import React from 'react';
import { AbsoluteFill, useCurrentFrame, interpolate, Easing } from 'remotion';
import { P } from './duoParts';

export const FOLD_FPS = 30;
export const FOLD_FRAMES = 150;

const W = 1080, H = 1920, HINGE = 540;
const PHONE = { x: 119, y: 570, w: 842, h: 601, r: 35 };
const CLOSED_SHIFT = 1080 / 2 - (PHONE.x + HINGE) / 2; // centre the closed phone (~210 px)

const ease = Easing.bezier(0.65, 0, 0.35, 1);
const clampOpts = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' };

// Stage values for a given progress frame. Exported so stills can ask for exact angles.
export const stage = (f) => ({
  angle: interpolate(f, [18, 72], [0, 180], { ...clampOpts, easing: ease }),
  shift: interpolate(f, [76, 98], [0, 1], { ...clampOpts, easing: ease }),
  spin: interpolate(f, [104, 134], [0, 180], { ...clampOpts, easing: ease }), // turn round to the cover screen
});

// Cover (outer) screen of the closed Duo, as it reads after the turn: hinge side on the LEFT (straight edge),
// rounded outer corners on the right, Center Stage punch-hole at the top outer corner. Screen off. No logo.
const coverFace = (() => {
  const { y, h, r } = PHONE, x = PHONE.x, w = HINGE - PHONE.x;
  const body = (i, rr) => `M${x + i} ${y + i}H${x + w - rr}A${rr - i} ${rr - i} 0 0 1 ${x + w - i} ${y + rr}V${y + h - rr}A${rr - i} ${rr - i} 0 0 1 ${x + w - rr} ${y + h - i}H${x + i}Z`;
  return `
  <defs>
    <linearGradient id="dfCoverSheen" x1="${x}" y1="${y}" x2="${x + w}" y2="${y + h * 0.7}" gradientUnits="userSpaceOnUse">
      <stop stop-color="#7a91b0" stop-opacity="0"/><stop offset=".35" stop-color="#7a91b0" stop-opacity="0"/>
      <stop offset=".5" stop-color="#7a91b0" stop-opacity=".13"/><stop offset=".66" stop-color="#7a91b0" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <path d="${body(0, r)}" fill="url(#paint1_linear_0_1)"/>
  <path d="${body(5, r)}" fill="#111827"/>
  <path d="M${x + 12} ${y + 14}H${x + w - r}A${r - 14} ${r - 14} 0 0 1 ${x + w - 14} ${y + r}V${y + h - r}A${r - 14} ${r - 14} 0 0 1 ${x + w - r} ${y + h - 14}H${x + 12}Z" fill="#05070d"/>
  <path d="M${x + 12} ${y + 14}H${x + w - r}A${r - 14} ${r - 14} 0 0 1 ${x + w - 14} ${y + r}V${y + h - r}A${r - 14} ${r - 14} 0 0 1 ${x + w - r} ${y + h - 14}H${x + 12}Z" fill="url(#dfCoverSheen)"/>
  <circle cx="${x + w - 52}" cy="${y + 50}" r="11" fill="#000" stroke="#1c2536" stroke-width="2"/>
  <circle cx="${x + w - 55}" cy="${y + 47}" r="3" fill="#3d5577" fill-opacity=".8"/>
  <path d="M${x + 2} ${y + 8}V${y + h - 8}" stroke="#7790a8" stroke-opacity=".55" stroke-width="3"/>`;
})();

const Svg = ({ html, style, viewBox = `0 0 ${W} ${H}` }) => (
  <svg width={W} height={H} viewBox={viewBox} fill="none" style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible', ...style }}
    dangerouslySetInnerHTML={{ __html: html }} />
);

// Forearm continues past the canvas edge so nothing looks cut when the scene slides right.
const LEFT_ARM_EXT = '<path d="M0 1698L-90 1960L0 1960Z" fill="#89543F"/><path d="M0 1920H140L130 1960H0Z" fill="#AD7355"/>';
const RIGHT_ARM_EXT = '<path d="M1080 1708L1155 1960L1080 1960Z" fill="#AD7355"/><path d="M1080 1920H948L952 1960H1080Z" fill="#AD7355"/>';

// Back of the right half, drawn as it reads once folded shut (outer edge on the LEFT, hinge on the right).
// Navy glass, mirror-polished frame, camera pill at the top outer corner with the flash toward the hinge. No logo.
const backFace = (() => {
  const { y, h, r } = PHONE, w = HINGE - PHONE.x; // 421 wide
  const x = HINGE; // drawn in the right half's own box
  return `
  <defs>
    <linearGradient id="dfBackGlass" x1="${x}" y1="${y}" x2="${x + w}" y2="${y + h}" gradientUnits="userSpaceOnUse">
      <stop stop-color="#22355a"/><stop offset=".45" stop-color="#16243f"/><stop offset="1" stop-color="#0f1a30"/>
    </linearGradient>
    <linearGradient id="dfBackSheen" x1="${x}" y1="${y}" x2="${x + w * 0.9}" y2="${y + h * 0.6}" gradientUnits="userSpaceOnUse">
      <stop stop-color="#9fb4d6" stop-opacity="0"/><stop offset=".42" stop-color="#9fb4d6" stop-opacity="0"/>
      <stop offset=".52" stop-color="#9fb4d6" stop-opacity=".16"/><stop offset=".64" stop-color="#9fb4d6" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <path d="M${x + r} ${y}H${x + w}V${y + h}H${x + r}A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z" fill="url(#paint1_linear_0_1)"/>
  <path d="M${x + r} ${y + 6}H${x + w - 2}V${y + h - 6}H${x + r}A${r - 6} ${r - 6} 0 0 1 ${x + 6} ${y + h - r}V${y + r}A${r - 6} ${r - 6} 0 0 1 ${x + r} ${y + 6}Z" fill="url(#dfBackGlass)"/>
  <path d="M${x + r} ${y + 6}H${x + w - 2}V${y + h - 6}H${x + r}A${r - 6} ${r - 6} 0 0 1 ${x + 6} ${y + h - r}V${y + r}A${r - 6} ${r - 6} 0 0 1 ${x + r} ${y + 6}Z" fill="url(#dfBackSheen)"/>
  <rect x="${x + 26}" y="${y + 26}" width="196" height="74" rx="37" fill="#0c1426" stroke="#3a4f70" stroke-width="2"/>
  <circle cx="${x + 64}" cy="${y + 63}" r="26" fill="#05070d" stroke="#52698c" stroke-width="3"/>
  <circle cx="${x + 64}" cy="${y + 63}" r="12" fill="#101c33"/><circle cx="${x + 59}" cy="${y + 57}" r="4" fill="#5b7aa8" fill-opacity=".7"/>
  <circle cx="${x + 132}" cy="${y + 63}" r="26" fill="#05070d" stroke="#52698c" stroke-width="3"/>
  <circle cx="${x + 132}" cy="${y + 63}" r="12" fill="#101c33"/><circle cx="${x + 127}" cy="${y + 57}" r="4" fill="#5b7aa8" fill-opacity=".7"/>
  <circle cx="${x + 190}" cy="${y + 63}" r="11" fill="#e8dcc0" fill-opacity=".85"/>
  <path d="M${x + w - 1} ${y + 8}V${y + h - 8}" stroke="#7790a8" stroke-opacity=".5" stroke-width="3"/>`;
})();

// A half of the phone front: the full phone art inside a box that only shows one side of the hinge.
const Half = ({ side, children, style }) => {
  const left = side === 'L' ? 0 : HINGE;
  return (
    <div style={{ position: 'absolute', left, top: 0, width: HINGE, height: H, overflow: 'hidden', ...style }}>
      <div style={{ position: 'absolute', left: -left, top: 0, width: W, height: H }}>{children}</div>
    </div>
  );
};

const Thumbs = ({ leftHand, rightHand }) => (<>
  <Svg html={P['left-thumb']} style={leftHand} />
  <Svg html={P['right-thumb']} style={rightHand} />
</>);

export const DuoFoldScene = ({ f }) => {
  const { angle, shift, spin } = stage(f);
  const rad = (angle * Math.PI) / 180;
  // Both hands fold it: the right hand rides the outer edge in until the half is upright,
  // then keeps hold of the closed phone's hinge-side edge.
  const edgeX = angle <= 90 ? HINGE + (PHONE.x + PHONE.w - HINGE) * Math.cos(rad) : HINGE;
  // Turn: both hands stay on the side edges, which close in as the closed phone turns edge-on.
  const CW = HINGE - PHONE.x, cx = PHONE.x + CW / 2, srad = (spin * Math.PI) / 180;
  const k = Math.max(0.74, Math.abs(Math.cos(srad))); // hands ease in a little but never cross
  const spinning = spin > 0;
  const leftDx = spinning ? (cx - (CW / 2) * k) - PHONE.x : 0;
  const handDx = spinning ? (cx + (CW / 2) * k) - (PHONE.x + PHONE.w) : edgeX - (PHONE.x + PHONE.w);
  const lift = -24 * Math.sin(rad) - 30 * Math.sin(srad);
  const handDy = -24 * Math.sin(rad);
  const rightHand = { transform: `translate(${handDx}px, ${spinning ? lift : handDy}px) rotate(${-5 * Math.min(1, angle / 90)}deg)`, transformOrigin: '1000px 1900px' };
  const leftHand = { transform: `translate(${leftDx}px, ${spinning ? lift : 0}px)`, transformOrigin: '80px 1900px' };
  const thumbsOnTop = spin < 3 || spin > 177;
  const pop = 1 + 0.05 * Math.sin(srad);
  const frontShade = Math.min(1, Math.sin(Math.min(rad, Math.PI / 2))) * 0.55; // front darkens as it turns away
  const backShade = angle > 90 ? 0.5 * (1 - (angle - 90) / 90) : 0.5; // back brightens as it faces us
  const dx = CLOSED_SHIFT * shift;

  return (
    <AbsoluteFill style={{ background: '#0b1020', overflow: 'hidden' }}>
      <Svg html={`<defs>${P.defs}</defs>${P.background}`} />
      <div style={{ position: 'absolute', inset: 0, transform: `translateX(${dx}px)` }}>
        <Svg html={LEFT_ARM_EXT + P['left-hand-and-forearm']} style={leftHand} />
        {/* right arm stays on the phone and pushes the right half shut */}
        <Svg html={RIGHT_ARM_EXT + P['right-hand-and-forearm']} style={rightHand} />

        {!thumbsOnTop && <Thumbs leftHand={leftHand} rightHand={rightHand} />}

        {/* closed phone turning round to the cover screen (replaces the fold rig once the turn starts) */}
        {spinning && (
          <div style={{ position: 'absolute', inset: 0, perspective: 2600, perspectiveOrigin: `${cx}px ${PHONE.y + PHONE.h / 2}px` }}>
            <div style={{ position: 'absolute', left: PHONE.x, top: 0, width: CW, height: H, transformStyle: 'preserve-3d',
              transformOrigin: `${CW / 2}px ${PHONE.y + PHONE.h / 2}px`, transform: `rotateY(${spin}deg) scale(${pop})` }}>
              {/* solid 11.3 mm body: two side walls between the faces */}
              {[0, CW].map((ex) => (
                <div key={ex} style={{ position: 'absolute', left: ex - 28, top: PHONE.y + 4, width: 56, height: PHONE.h - 8,
                  transformOrigin: '50% 50%', transform: 'rotateY(90deg)', borderRadius: 26,
                  background: 'linear-gradient(180deg,#8aa2bb 0%,#2b3f5c 30%,#5f7894 60%,#1b2a42 100%)' }} />
              ))}
              <div style={{ position: 'absolute', inset: 0, backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden', transform: 'translateZ(28px)' }}>
                <div style={{ position: 'absolute', left: -HINGE, top: 0, width: W, height: H }}><Svg html={backFace} /></div>
              </div>
              <div style={{ position: 'absolute', inset: 0, backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden',
                transform: 'rotateY(180deg) translateZ(28px)', transformOrigin: `${CW / 2}px 0px` }}>
                <div style={{ position: 'absolute', left: -PHONE.x, top: 0, width: W, height: H }}><Svg html={coverFace} /></div>
              </div>
            </div>
          </div>
        )}

        {!spinning && <div style={{ position: 'absolute', inset: 0, perspective: 2600, perspectiveOrigin: `${HINGE}px ${PHONE.y + PHONE.h / 2}px` }}>
          {/* left half stays in the hand */}
          <Half side="L"><Svg html={P['unfolded-phone']} /></Half>

          {/* right half swings shut around the hinge */}
          <div style={{ position: 'absolute', left: HINGE, top: 0, width: HINGE, height: H, transformStyle: 'preserve-3d',
            transformOrigin: `0px ${PHONE.y + PHONE.h / 2}px`, transform: `rotateY(${-angle}deg)` }}>
            {/* outer metal edge, so the half has thickness while it turns */}
            <div style={{ position: 'absolute', left: PHONE.x + PHONE.w - HINGE - 2, top: PHONE.y + PHONE.r * 0.6, width: 16, height: PHONE.h - PHONE.r * 1.2,
              transformOrigin: '0px 50%', transform: 'rotateY(90deg)', borderRadius: 8,
              background: 'linear-gradient(180deg,#8aa2bb 0%,#2b3f5c 30%,#5f7894 60%,#1b2a42 100%)' }} />
            <div style={{ position: 'absolute', inset: 0, backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden', overflow: 'hidden' }}>
              <div style={{ position: 'absolute', left: -HINGE, top: 0, width: W, height: H }}>
                <Svg html={P['unfolded-phone'] + P['phone-buttons']} />
                <Svg html={`<path d="M${HINGE} ${PHONE.y}H${PHONE.x + PHONE.w - PHONE.r}A${PHONE.r} ${PHONE.r} 0 0 1 ${PHONE.x + PHONE.w} ${PHONE.y + PHONE.r}V${PHONE.y + PHONE.h - PHONE.r}A${PHONE.r} ${PHONE.r} 0 0 1 ${PHONE.x + PHONE.w - PHONE.r} ${PHONE.y + PHONE.h}H${HINGE}Z" fill="#000" fill-opacity="${frontShade}"/>`} />
              </div>
            </div>
            <div style={{ position: 'absolute', inset: 0, backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden', transform: 'rotateY(180deg)', transformOrigin: `${(HINGE - PHONE.x) / 2}px 0px` }}>
              <div style={{ position: 'absolute', left: -HINGE, top: 0, width: W, height: H }}>
                <Svg html={backFace} />
                <Svg html={`<rect x="${HINGE}" y="${PHONE.y}" width="${HINGE - PHONE.x}" height="${PHONE.h}" rx="${PHONE.r}" fill="#000" fill-opacity="${backShade}"/>`} />
              </div>
            </div>
          </div>
        </div>}

        {/* thumbs sit on the front; during the turn they tuck behind the phone */}
        {thumbsOnTop && <Thumbs leftHand={leftHand} rightHand={rightHand} />}
      </div>
    </AbsoluteFill>
  );
};

export const DuoFold = () => <DuoFoldScene f={useCurrentFrame()} />;
export const DuoUnfold = () => <DuoFoldScene f={FOLD_FRAMES - 1 - useCurrentFrame()} />;

// Stills at exact hinge angles: pass ?props={"angle":90}
export const DuoFoldStill = ({ angle = 0, centred = 0, turn = 0 }) => {
  // invert the timeline to land on the requested state; turn = 0..180 degrees of the closed-phone turn
  const f = turn > 0 ? (turn >= 180 ? 149 : 104 + 30 * invEase(turn / 180))
    : angle <= 0 ? 0
    : angle >= 180 ? (centred ? 101 : 74)
    : 18 + 54 * invEase(angle / 180);
  return <DuoFoldScene f={f} />;
};
function invEase(y) { let lo = 0, hi = 1; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; ease(m) < y ? (lo = m) : (hi = m); } return (lo + hi) / 2; }
