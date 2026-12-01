// Renders scene.html frame by frame. Usage:
//   node render.mjs stills 1.0 3.5 12     -> PNG frames at those seconds into ./frames
//   node render.mjs video out.mp4         -> one full-quality 1080x1920 30fps file
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const timing = JSON.parse(fs.readFileSync(path.join(dir, process.env.TIMING || 'timing.json'), 'utf8'));
const FPS = 30;
const [mode, ...rest] = process.argv.slice(2);

const browser = await chromium.launch({ args: ['--allow-file-access-from-files', '--disable-web-security'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', (e) => { console.error('PAGE ERROR', e.message); process.exitCode = 1; });
if (process.env.WAVE) await page.addInitScript((w) => { window.WAVE = w; }, process.env.WAVE);
await page.goto(pathToFileURL(path.join(dir, process.env.SCENE || 'scene.html')).href);
const total = await page.evaluate((t) => init(t), timing);

if (mode === 'stills') {
  fs.mkdirSync(path.join(dir, 'frames'), { recursive: true });
  for (const s of rest) {
    await page.evaluate((t) => draw(t), Number(s));
    await page.locator('#c').screenshot({ path: path.join(dir, 'frames', `t${Number(s).toFixed(2)}.png`) });
  }
} else {
  const out = rest[0];
  const n = Math.round(total * FPS);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-i', path.join(dir, process.env.VOICE || 'voice.wav'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-t', String(n / FPS), '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < n; f++) {
    const b64 = await page.evaluate((t) => { draw(t); return document.getElementById('c').toDataURL('image/jpeg', 0.97).slice(23); }, f / FPS);
    if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise((r) => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log(`frame ${f}/${n}`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  console.log('done', out, n, 'frames');
}
await browser.close();
