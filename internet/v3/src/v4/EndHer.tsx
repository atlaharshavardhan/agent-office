import React from 'react';
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from 'remotion';
import { hash } from '../lib/anim';
import { FONT } from '../lib/palette';
import { Notif } from './Story';
/* Part 2 ending: the open loop and the follow call to action. 9:16. */
const sm = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * (3 - 2 * x); };
export const END_FRAMES = 135;
export const EndHer: React.FC = () => { const t = useCurrentFrame() / 30;
  return (<AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 40%, #14205a 0%, #070a22 70%)' }}>
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>{[...Array(60)].map((_, k) => <circle key={k} cx={hash(k) * 1080} cy={hash(k + 40) * 1920} r={1 + hash(k + 3) * 1.6} fill="#cfd8ff" opacity={0.25 + 0.25 * Math.sin(t * 1.2 + k)} />)}</svg>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 640, textAlign: 'center', opacity: sm((t - 0.3) / 0.5) }}><div style={{ font: `900 130px/1.1 ${FONT.ui}`, color: '#fff' }}>Follow for</div><div style={{ font: `900 170px/1.1 ${FONT.ui}`, color: '#ffd38a' }}>more</div>
      <div style={{ display: 'inline-block', marginTop: 70, padding: '24px 60px', borderRadius: 60, background: '#ffd38a', font: `900 64px/1 ${FONT.ui}`, color: '#2a1630' }}>@TheInvisiTech</div></div>
    <div style={{ position: 'absolute', left: 0, right: 0, top: 1330, textAlign: 'center', opacity: sm((t - 1.4) / 0.6), transform: `scale(${0.85 + 0.15 * sm((t - 1.4) / 0.6)})` }}><Img src={staticFile('logo.png')} style={{ width: 230, height: 230, objectFit: 'contain', filter: 'drop-shadow(0 0 30px rgba(127,212,255,.6))' }} /><div style={{ font: `900 96px/1.1 ${FONT.ui}`, color: '#fff', letterSpacing: '0.02em', marginTop: 14 }}>Invisi<span style={{ color: '#7fd4ff' }}>Tech</span></div></div>
  </AbsoluteFill>); };

/* 29 Nov: HER finger (red nail polish) comes in and taps the notification; the tap opens the next scene (the packets arriving). Tap at 1.35 s, the picture pushes into the notification and brightens by 1.9 s. */
export const NotifHer: React.FC = () => { const t = useCurrentFrame() / 30, TX = 610, TY = 1040, inn = sm((t - 0.75) / 0.5), press = Math.max(0, 1 - Math.abs(t - 1.35) / 0.12), up = sm((t - 1.5) / 0.3), go = sm((t - 1.45) / 0.45);
  const fx = TX + 150 * (1 - inn) + 60 * up, fy = TY + 720 * (1 - inn) + 12 * press * -1 + 220 * up, rip = Math.max(0, Math.min(1, (t - 1.35) / 0.45)), SK = '#c98a5e', SKD = '#9a6034';
  return (<AbsoluteFill style={{ background: '#2a1a20' }}><AbsoluteFill style={{ transform: `scale(${1 + 1.6 * go * go})`, transformOrigin: `${TX - 80}px ${TY}px` }}><Notif who="Arjun" />
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
      {t > 1.35 && rip < 1 && <><circle cx={TX} cy={TY} r={20 + 150 * rip} fill="none" stroke="#fff3d6" strokeWidth={8 * (1 - rip)} opacity={0.9 * (1 - rip)} /><circle cx={TX} cy={TY} r={10 + 70 * rip} fill="#fff3d6" opacity={0.35 * (1 - rip)} /></>}
      <g transform={`translate(${fx} ${fy}) rotate(-34) scale(${0.8 * (1 - 0.05 * press)})`} style={{ filter: 'drop-shadow(-10px 16px 18px rgba(0,0,0,.45))' }} opacity={inn}>
        {/* 29 Nov: a SHORT index finger on a real hand (curled fingers, thumb, coral sleeve), not one long stick */}
        <rect x={-150} y={640} width={330} height={1200} rx={40} fill="#ff7a59" /><rect x={-150} y={640} width={330} height={46} rx={20} fill="#c9543a" />
        <path d="M -120 420 Q -150 330 -70 300 L 150 300 Q 205 330 190 470 L 170 680 L -120 680 Z" fill={SK} />
        <path d="M -118 430 Q -190 400 -200 330 Q -196 290 -160 300 Q -120 330 -84 352 Z" fill={SK} /><path d="M -196 326 Q -190 300 -166 304" stroke={SKD} strokeOpacity={0.5} strokeWidth={4} fill="none" />
        {[0, 1, 2].map((q) => <g key={q}><rect x={52 + q * 50} y={278 - q * 8 + q * q * 9} width={50} height={104} rx={24} fill={SK} stroke={SKD} strokeOpacity={0.45} strokeWidth={3} /><rect x={62 + q * 50} y={348 - q * 8 + q * q * 9} width={30} height={24} rx={11} fill="#c21840" /></g>)}
        <path d="M -44 330 L -46 20 Q -50 -20 -44 -40 Q -38 -64 0 -64 Q 38 -64 44 -40 Q 50 -20 46 20 L 48 330 Z" fill={SK} />
        <path d="M 22 -58 Q 44 -50 44 -30 L 48 330 L 26 330 Z" fill={SKD} opacity={0.3} />
        <path d="M -30 -8 Q -34 -40 -26 -50 Q -16 -60 0 -60 Q 16 -60 26 -50 Q 34 -40 30 -8 Q 0 2 -30 -8 Z" fill="#c21840" /><path d="M -16 -48 Q -20 -34 -17 -18" stroke="#fff" strokeOpacity={0.55} strokeWidth={6} strokeLinecap="round" fill="none" />
        <path d="M -40 130 Q 0 142 40 130" stroke={SKD} strokeOpacity={0.5} strokeWidth={4} fill="none" /><path d="M -42 250 Q 0 262 44 250" stroke={SKD} strokeOpacity={0.4} strokeWidth={4} fill="none" />
      </g></svg></AbsoluteFill>
    <AbsoluteFill style={{ background: '#fff3d6', opacity: 0.85 * sm((t - 1.7) / 0.25) }} /></AbsoluteFill>); };
