// iPhone Duo close clip (simple version Harsh asked for):
// both hands close the two halves together like a book (screens meet inside),
// then the closed phone turns to the right to show the front (cover) screen.
// Built from the 2D Figma art (node 1:74). DuoOpen plays it backwards.
import React from 'react';
import { AbsoluteFill, useCurrentFrame, interpolate, Easing } from 'remotion';
import { P } from './duoParts';

export const CLOSE_FPS = 30;
export const CLOSE_FRAMES = 120;

const W = 1080, H = 1920, HINGE = 540;
const PHONE = { x: 119, y: 570, w: 842, h: 601, r: 35 };
const HW = HINGE - PHONE.x;            // half width, 421
const CY = PHONE.y + PHONE.h / 2;      // vertical centre
const T = 28;                          // thickness of one half (~5.2 mm)

const ease = Easing.bezier(0.65, 0, 0.35, 1);
const cl = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease };
export const closeStage = (f) => ({
  fold: interpolate(f, [15, 62], [0, 90], cl),   // each half turns 90 deg -> closed
  turn: interpolate(f, [38, 88], [0, 90], cl),   // closed phone turns right to the cover screen (starts while closing)
});

const Svg = ({ html, style }) => (
  <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} fill="none"
    style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible', ...style }} dangerouslySetInnerHTML={{ __html: html }} />
);
const ARM_EXT_L = '<path d="M0 1698L-90 1960L0 1960Z" fill="#89543F"/>';
const ARM_EXT_R = '<path d="M1080 1708L1155 1960L1080 1960Z" fill="#AD7355"/>';
const EDGE = 'linear-gradient(180deg,#8aa2bb 0%,#2b3f5c 30%,#5f7894 60%,#1b2a42 100%)';
const hidden = { backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden' };

// Outer faces, drawn in a half's own 421 x 1920 box (x = 0 is the half's left side as you look at it).
const roundRect = (x, y, w, h, rl, rr) =>
  `M${x + rl} ${y}H${x + w - rr}A${rr} ${rr} 0 0 1 ${x + w} ${y + rr}V${y + h - rr}A${rr} ${rr} 0 0 1 ${x + w - rr} ${y + h}H${x + rl}A${rl} ${rl} 0 0 1 ${x} ${y + h - rl}V${y + rl}A${rl} ${rl} 0 0 1 ${x + rl} ${y}Z`;
// Cover screen (front when closed): hinge side on the left after the turn, punch-hole at the top outer corner.
const COVER = (() => {
  const { y, h, r } = PHONE, w = HW;
  return `<defs><linearGradient id="dcSheen" x1="0" y1="${y}" x2="${w}" y2="${y + h * 0.7}" gradientUnits="userSpaceOnUse">
    <stop stop-color="#7a91b0" stop-opacity="0"/><stop offset=".35" stop-color="#7a91b0" stop-opacity="0"/>
    <stop offset=".5" stop-color="#7a91b0" stop-opacity=".13"/><stop offset=".66" stop-color="#7a91b0" stop-opacity="0"/></linearGradient></defs>
  <path d="${roundRect(0, y, w, h, 6, r)}" fill="url(#paint1_linear_0_1)"/>
  <path d="${roundRect(5, y + 5, w - 10, h - 10, 4, r - 5)}" fill="#111827"/>
  <path d="${roundRect(12, y + 14, w - 26, h - 28, 3, r - 14)}" fill="#05070d"/>
  <path d="${roundRect(12, y + 14, w - 26, h - 28, 3, r - 14)}" fill="url(#dcSheen)"/>
  <circle cx="${w - 52}" cy="${y + 50}" r="11" fill="#000" stroke="#1c2536" stroke-width="2"/>
  <circle cx="${w - 55}" cy="${y + 47}" r="3" fill="#3d5577" fill-opacity=".8"/>`;
})();
// Back of the camera half: navy glass, camera pill at the top outer corner. No logo.
const BACK = (() => {
  const { y, h, r } = PHONE, w = HW;
  return `<defs><linearGradient id="dcGlass" x1="0" y1="${y}" x2="${w}" y2="${y + h}" gradientUnits="userSpaceOnUse">
    <stop stop-color="#22355a"/><stop offset=".45" stop-color="#16243f"/><stop offset="1" stop-color="#0f1a30"/></linearGradient></defs>
  <path d="${roundRect(0, y, w, h, r, 6)}" fill="url(#paint1_linear_0_1)"/>
  <path d="${roundRect(6, y + 6, w - 10, h - 12, r - 6, 4)}" fill="url(#dcGlass)"/>
  <rect x="26" y="${y + 26}" width="196" height="74" rx="37" fill="#0c1426" stroke="#3a4f70" stroke-width="2"/>
  <circle cx="64" cy="${y + 63}" r="26" fill="#05070d" stroke="#52698c" stroke-width="3"/>
  <circle cx="132" cy="${y + 63}" r="26" fill="#05070d" stroke="#52698c" stroke-width="3"/>
  <circle cx="190" cy="${y + 63}" r="11" fill="#e8dcc0" fill-opacity=".85"/>`;
})();

// One half as a thin box: screen on the front, outer face on the back, metal edge on the outer side.
const HalfBox = ({ side, fold }) => {
  const L = side === 'L';
  const shade = 0.55 * Math.sin((fold * Math.PI) / 180);
  return (
    <div style={{ position: 'absolute', left: L ? PHONE.x : HINGE, top: 0, width: HW, height: H, transformStyle: 'preserve-3d',
      transformOrigin: `${L ? HW : 0}px ${CY}px 0px`, transform: `rotateY(${L ? fold : -fold}deg)` }}>
      {/* screen half (front) */}
      <div style={{ position: 'absolute', inset: 0, overflow: 'hidden', ...hidden }}>
        <div style={{ position: 'absolute', left: L ? -PHONE.x : -HINGE, top: 0, width: W, height: H }}>
          <Svg html={P['unfolded-phone'] + (L ? '' : P['phone-buttons'])} />
        </div>
        <div style={{ position: 'absolute', left: 0, top: PHONE.y, width: HW, height: PHONE.h, background: '#000', opacity: shade }} />
      </div>
      {/* outer face (back) */}
      <div style={{ position: 'absolute', inset: 0, ...hidden, transform: `translateZ(${-T}px) rotateY(180deg)`, transformOrigin: `${HW / 2}px 0px` }}>
        <Svg html={L ? COVER : BACK} />
      </div>
      {/* outer metal edge */}
      <div style={{ position: 'absolute', left: (L ? 0 : HW) - T / 2, top: PHONE.y + 6, width: T, height: PHONE.h - 12, borderRadius: T / 2,
        background: EDGE, transform: `translateZ(${-T / 2}px) rotateY(90deg)`, transformOrigin: '50% 50%' }} />
    </div>
  );
};

export const DuoCloseScene = ({ f }) => {
  const { fold, turn } = closeStage(f);
  const c = Math.cos((fold * Math.PI) / 180);
  // hands ride the outer edges in, then keep the closed phone's width (they hold its sides after the turn)
  const reach = Math.max(c * HW, (HW / 2) * Math.sin((turn * Math.PI) / 180), 125);
  const leftHand = { transform: `translateX(${HINGE - reach - PHONE.x}px)` };
  const rightHand = { transform: `translateX(${HINGE + reach - (PHONE.x + PHONE.w)}px)` };
  const thumbsOnTop = fold < 20 || turn > 80;
  const zc = (HW / 2) * Math.sin((fold * Math.PI) / 180); // keep the closed phone at the same depth
  const thumbs = <><Svg html={P['left-thumb']} style={leftHand} /><Svg html={P['right-thumb']} style={rightHand} /></>;

  return (
    <AbsoluteFill style={{ background: '#0b1020', overflow: 'hidden' }}>
      <Svg html={`<defs>${P.defs}</defs>${P.background}`} />
      <Svg html={ARM_EXT_L + P['left-hand-and-forearm']} style={leftHand} />
      <Svg html={ARM_EXT_R + P['right-hand-and-forearm']} style={rightHand} />
      {!thumbsOnTop && thumbs}
      <div style={{ position: 'absolute', inset: 0, perspective: 2600, perspectiveOrigin: `${HINGE}px ${CY}px` }}>
        <div style={{ position: 'absolute', inset: 0, transformStyle: 'preserve-3d',
          transformOrigin: `${HINGE}px ${CY}px ${zc}px`, transform: `translateZ(${-zc}px) rotateY(${turn}deg)` }}>
          <HalfBox side="L" fold={fold} />
          <HalfBox side="R" fold={fold} />
        </div>
      </div>
      {thumbsOnTop && thumbs}
    </AbsoluteFill>
  );
};

export const DuoClose = () => <DuoCloseScene f={useCurrentFrame()} />;
export const DuoOpen = () => <DuoCloseScene f={CLOSE_FRAMES - 1 - useCurrentFrame()} />;
export const DuoCloseStill = ({ frame = 0 }) => <DuoCloseScene f={frame} />;
