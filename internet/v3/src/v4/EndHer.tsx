import React from 'react';
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from 'remotion';
import { hash } from '../lib/anim';
import { FONT } from '../lib/palette';
import { Notif, Limb, solveWrist } from './Story';
const HSV = 1.25;
/* Part 2 ending: the open loop and the follow call to action. 9:16. */
const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); };
export const END_FRAMES = 135;
export const EndHer: React.FC = () => { const t = useCurrentFrame() / 30;
  /* 29 Nov (Harsh): proper end card: the logo in the MIDDLE with the name, below it "Follow for more", then Like and Comment. Everything is on screen within 0.6 s (the card is short). */
  const a = sm(t / 0.3), b = sm((t - 0.15) / 0.3), c = sm((t - 0.3) / 0.3), pop = 1 + 0.04 * Math.sin(t * 5);
  const pill = (bg: string, col: string): React.CSSProperties => ({ display: 'flex', alignItems: 'center', gap: 18, padding: '22px 44px', borderRadius: 60, background: bg, color: col, font: `900 54px/1 ${FONT.ui}`, boxShadow: '0 12px 26px rgba(0,0,0,.45)' });
  return (<AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 38%, #16246a 0%, #070a22 72%)' }}>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>{[...Array(60)].map((_, k) => <circle key={k} cx={hash(k) * 1080} cy={hash(k + 40) * 1920} r={1 + hash(k + 3) * 1.6} fill="#cfd8ff" opacity={0.25 + 0.25 * Math.sin(t * 1.2 + k)} />)}
      <circle cx={540} cy={640} r={250 + 10 * Math.sin(t * 3)} fill="none" stroke="#7fd4ff" strokeOpacity={0.25 * a} strokeWidth={3} /><circle cx={540} cy={640} r={300 + 14 * Math.sin(t * 3 + 1)} fill="none" stroke="#ffd38a" strokeOpacity={0.16 * a} strokeWidth={2} /></svg>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 440, textAlign: 'center', opacity: a, transform: `scale(${0.8 + 0.2 * a})` }}>
      <div style={{ display: 'inline-block', width: 400, height: 400, borderRadius: 200, background: '#fff', boxShadow: '0 0 70px rgba(127,212,255,.55), 0 18px 40px rgba(0,0,0,.5)', overflow: 'hidden' }}><Img src={staticFile('logo.png')} style={{ width: 400, height: 400, objectFit: 'cover' }} /></div>
      <div style={{ font: `900 112px/1.1 ${FONT.ui}`, color: '#fff', letterSpacing: '0.02em', marginTop: 34 }}>Invisi<span style={{ color: '#7fd4ff' }}>Tech</span></div>
      <div style={{ font: `700 44px/1.2 ${FONT.ui}`, color: '#b9c6ff', marginTop: 6 }}>@TheInvisiTech</div></div>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 1150, display: 'flex', justifyContent: 'center', opacity: b, transform: `translateY(${(1 - b) * 30}px) scale(${pop})` }}><div style={{ ...pill('#ffd38a', '#2a1630'), font: `900 74px/1 ${FONT.ui}`, padding: '30px 64px' }}>Follow for more</div></div>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 1330, display: 'flex', justifyContent: 'center', gap: 34, opacity: c, transform: `translateY(${(1 - c) * 30}px)` }}>
      <div style={pill('#1c2a70', '#fff')}><svg width={58} height={58} viewBox="0 0 24 24"><path d="M12 21s-7.5-4.6-10-9.3C.3 8 2.2 4 6 4c2.1 0 3.6 1.1 4.5 2.4h3C14.400 5.100 15.900 4 18 4c3.800 0 5.700 4 4 7.700C19.500 16.400 12 21 12 21z" fill="#ff5a7a" /></svg>Like</div>
      <div style={pill('#1c2a70', '#fff')}><svg width={58} height={58} viewBox="0 0 24 24"><path d="M4 4h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-8l-5 4v-4H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" fill="#7fd4ff" /></svg>Comment</div></div>
  </AbsoluteFill>); };

/* 29 Nov: HER finger (red nail polish) comes in and taps the notification; the tap opens the next scene (the packets arriving). Tap at 1.35 s, the picture pushes into the notification and brightens by 1.9 s. */
export const NotifHer: React.FC = () => { const t = useCurrentFrame() / 30, TX = 610, TY = 1040, inn = sm((t - 0.75) / 0.5), press = Math.max(0, 1 - Math.abs(t - 1.35) / 0.12), up = sm((t - 1.5) / 0.3), go = sm((t - 1.45) / 0.45);
  const fx = TX + 150 * (1 - inn) + 60 * up, fy = TY + 720 * (1 - inn) + 12 * press * -1 + 220 * up, rip = Math.max(0, Math.min(1, (t - 1.35) / 0.45));
  return (<AbsoluteFill style={{ background: '#2a1a20' }}><AbsoluteFill style={{ transform: `scale(${1 + 1.6 * go * go})`, transformOrigin: `${TX - 80}px ${TY}px` }}><Notif who="Arjun" />
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
      {t > 1.35 && rip < 1 && <><circle cx={TX} cy={TY} r={20 + 150 * rip} fill="none" stroke="#fff3d6" strokeWidth={8 * (1 - rip)} opacity={0.9 * (1 - rip)} /><circle cx={TX} cy={TY} r={10 + 70 * rip} fill="#fff3d6" opacity={0.35 * (1 - rip)} /></>}
      {/* 29 Nov: her REAL hand from the room scene (same drawing: pointing index, curled fingers, thumb, red nails, coral sleeve), not a hand-made shape */}
      <defs><filter id="blur6"><feGaussianBlur stdDeviation="6" /></filter></defs>
      <g transform={`translate(${fx} ${fy}) scale(${2.0 * (1 - 0.04 * press)})`} opacity={inn}><Limb anchor={[190, 760]} wrist={solveWrist([190, 760], [0, 0], [-22 * HSV, -150 * HSV], -6)} side={1} bend={-6} point={1} lift={0.3 * (1 - press)} nail="#c21840" /></g></svg></AbsoluteFill>
    <AbsoluteFill style={{ background: '#fff3d6', opacity: 0.85 * sm((t - 1.7) / 0.25) }} /></AbsoluteFill>); };
