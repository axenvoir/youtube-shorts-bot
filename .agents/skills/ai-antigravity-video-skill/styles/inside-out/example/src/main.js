// Boot: fonts → script + timing → captions → shots (+ optional 3D/X-ray scene assets).
// Then draw(t) renders film time t (pure function of t).
// window.OP is the API tools/capture.mjs drives: ready, bootError, duration(), draw(t), frame(t, q), cues(), shots().
import { W, H, setCtx, ctx, clamp, eo, eio, rr } from './core/lib.js';
import { T, loadTiming } from './core/timing.js';
import { buildCaptions, drawCaption, captionList } from './core/captions.js';
import { buildShots } from './shots.js';

const cv = document.getElementById('cv');
setCtx(cv.getContext('2d'));
const OP = (window.OP = { ready: false });

// Deterministic floating particles for subtle depth & motion
const PARTICLES = Array.from({ length: 24 }, (_, k) => ({
  x: ((k * 173 + 61) % 980) + 50,
  y0: (k * 289 + 113) % H,
  r: 3 + (k % 4) * 2.2,
  vy: 34 + (k % 5) * 14,
  drift: 18 + (k % 3) * 12,
  phase: k * 1.17,
  alpha: 0.08 + (k % 4) * 0.04,
}));

function drawAmbientFX(t) {
  // Subtle floating particles
  ctx.save();
  for (const p of PARTICLES) {
    const y = ((p.y0 - t * p.vy) % H + H) % H;
    const x = p.x + Math.sin(t * 1.4 + p.phase) * p.drift;
    ctx.fillStyle = '#7CE8FF';
    ctx.globalAlpha = p.alpha;
    ctx.beginPath();
    ctx.arc(x, y, p.r, 0, Math.PI * 2);
    ctx.fill();
  }
  // Subtle cinematic edge vignette
  const g = ctx.createRadialGradient(W / 2, H * 0.45, W * 0.34, W / 2, H * 0.5, H * 0.68);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,0.34)');
  ctx.globalAlpha = 1;
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

function drawProgressBar(t) {
  const frac = clamp(t / Math.max(0.1, T.dur));
  const pad = 54;
  const barY = 74;
  const barW = W - pad * 2;
  const barH = 11;
  ctx.save();
  // Track
  ctx.fillStyle = 'rgba(255,255,255,0.18)';
  rr(pad, barY, barW, barH, 6);
  ctx.fill();
  // Active glowing gradient fill
  if (frac > 0.005) {
    const grad = ctx.createLinearGradient(pad, 0, pad + barW, 0);
    grad.addColorStop(0, '#38E8FF');
    grad.addColorStop(1, '#FFD84D');
    ctx.fillStyle = grad;
    rr(pad, barY, Math.max(12, barW * frac), barH, 6);
    ctx.fill();
  }
  ctx.restore();
}

function drawBgImage(img, lt, d, idx) {
  const dur = Math.max(0.1, d);
  const p = eio(clamp(lt / dur));
  // Alternate gentle Ken Burns pan & zoom across shots
  const zoom = 1.06 + 0.09 * p;
  const panX = (idx % 2 === 0 ? -1 : 1) * (p - 0.5) * 44;
  const panY = (idx % 3 === 0 ? -1 : 1) * (p - 0.5) * 26;
  const scale = Math.max(W / img.width, H / img.height) * zoom;
  const dw = img.width * scale;
  const dh = img.height * scale;
  const dx = (W - dw) / 2 + panX;
  const dy = (H - dh) / 2 + panY;

  ctx.save();
  ctx.drawImage(img, dx, dy, dw, dh);
  // Dark contrast scrim so pills & captions pop with high legibility
  const scrim = ctx.createLinearGradient(0, 0, 0, H);
  scrim.addColorStop(0, 'rgba(6, 14, 22, 0.55)');
  scrim.addColorStop(0.35, 'rgba(6, 14, 22, 0.18)');
  scrim.addColorStop(0.68, 'rgba(6, 14, 22, 0.28)');
  scrim.addColorStop(1, 'rgba(6, 14, 22, 0.72)');
  ctx.fillStyle = scrim;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

function computeShake(t) {
  let sx = 0, sy = 0;
  const cues = OP._cues || [];
  for (let k = 0; k < cues.length; k++) {
    const c = cues[k];
    if (c.type !== 'slam' && c.type !== 'thud') continue;
    const dt = t - c.t;
    if (dt >= 0 && dt < 0.24) {
      const decay = (1 - dt / 0.24) ** 2;
      const amp = (c.type === 'slam' ? 14 : 9) * (c.gain ?? 0.6) * decay;
      sx += Math.sin(dt * 115 + k) * amp;
      sy += Math.cos(dt * 97 + k * 2) * amp;
    }
  }
  return [sx, sy];
}

function draw(t) {
  t = clamp(t, 0, T.dur - 1e-4);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.letterSpacing = '0px';
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  const S = OP._shots; let i = S.length - 1; while (i > 0 && S[i].at > t) i--;
  const sh = S[i], end = i < S.length - 1 ? S[i + 1].at : T.dur, d = end - sh.at, lt = t - sh.at;

  // Camera: punch-in on cut + slow push + micro-shake on impact cues
  const punch = 1 + 0.13 * (1 - eo(clamp(lt / 0.30)));
  const drift = 1 + (sh.zoom ?? 0.06) * eio(clamp(lt / Math.max(0.1, d)));
  const [cx, cy] = sh.cam || [540, 900];
  const [sx, sy] = computeShake(t);

  const bgImg = OP._bgImages && OP._bgImages[i];

  ctx.save();
  ctx.translate(cx + sx, cy + sy);
  ctx.scale(punch * drift, punch * drift);
  ctx.translate(-cx, -cy);

  if (bgImg) {
    // Hybrid 3D mode: draw animated 3D Ken Burns background + crisp foreground overlay
    drawBgImage(bgImg, lt, d, i);
    ctx.save();
    ctx.globalAlpha = 1.0;
    sh.draw(lt, d, t, true);
    ctx.restore();
  } else {
    sh.draw(lt, d, t, false);
  }
  ctx.restore();

  drawAmbientFX(t);
  drawProgressBar(t);

  ctx.globalAlpha = 1; ctx.letterSpacing = '0px';
  if (i > 0 && lt < 0.10) {
    ctx.fillStyle = '#FFFFFF';
    ctx.globalAlpha = 0.45 * (1 - lt / 0.10);
    ctx.fillRect(0, 0, W, H);
    ctx.globalAlpha = 1;
  }
  // Short clean fade-in/out
  const fade = Math.min(clamp(t / 0.20), clamp((T.dur - t) / 0.28));
  if (fade < 1) { ctx.fillStyle = '#000'; ctx.globalAlpha = 1 - fade; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; }
  drawCaption(t);
}

async function loadOptionalBgImages(shotCount) {
  const map = {};
  try {
    const resp = await fetch('assets/manifest.json', { cache: 'no-store' });
    if (!resp.ok) return map;
    const manifest = await resp.json();
    const entries = manifest.shots || {};
    const cache = {};
    const loadImg = (src) => new Promise((resolve) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = src;
    });
    for (let idx = 0; idx < shotCount; idx++) {
      const src = entries[String(idx)];
      if (!src) continue;
      if (!cache[src]) cache[src] = await loadImg(src);
      if (cache[src]) map[idx] = cache[src];
    }
  } catch (_) {
    // Optional: silently fall back to pure 2D Canvas
  }
  return map;
}

(async () => {
  try {
    await document.fonts.load('900 100px Inter');
    const script = await (await fetch('script.json', { cache: 'no-store' })).json();
    await loadTiming();
    buildCaptions(script);
    const { shots, cues } = buildShots();
    shots.sort((a, b) => a.at - b.at);
    OP._shots = shots;
    OP._cues = cues.slice().sort((a, b) => a.t - b.t);
    OP._bgImages = await loadOptionalBgImages(shots.length);
    OP.script = script;
    OP.duration = () => T.dur;
    OP.draw = draw;
    OP.frame = (t, q = 0.92) => { draw(t); return cv.toDataURL('image/jpeg', q); };
    OP.shots = () => shots.map((s, i) => ({ id: s.id, at: +s.at.toFixed(3), end: +(i < shots.length - 1 ? shots[i + 1].at : T.dur).toFixed(3), note: s.note || '' }));
    OP.captions = () => captionList().map((c) => ({ s: +c.s.toFixed(3), e: +c.e.toFixed(3), text: c.words.map((w) => (w.hi ? '*' : '') + w.txt).join(' ') }));
    OP.cues = () => OP._cues;
    OP.ready = true;
    const q = new URLSearchParams(location.search);
    if (!q.has('capture')) {
      if (q.has('t')) draw(+q.get('t'));
      else {
        const audio = new Audio('data/mix.wav'); let t0 = null;
        const btn = document.getElementById('play'); btn.hidden = false;
        btn.onclick = () => { btn.hidden = true; t0 = performance.now(); audio.currentTime = 0; audio.play().catch(() => {}); };
        const loop = (now) => { const t = t0 == null ? 0 : (now - t0) / 1000; draw(t0 == null ? 0 : t); if (t0 != null && t > T.dur) { t0 = null; btn.hidden = false; } requestAnimationFrame(loop); };
        requestAnimationFrame(loop);
      }
    }
  } catch (e) { OP.bootError = String(e && e.stack || e); console.error(e); }
})();
