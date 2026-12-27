// HOLD YOUR BREATH FOR 3 MINUTES: flat 2D Inside Out explainer.
// Pure vector 2D Canvas shots matching the 10 lines of script.json.
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Le, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

// Local flat-2D helpers (matching Inside Out palette & flat rules)
function drawLungs(cx, cy, s, infl = 1, tint = C.pink, pulse = 0, shakeY = 0) {
  ctx.save();
  ctx.translate(cx, cy + shakeY);
  ctx.scale(s * (1 + infl * 0.14 + pulse * 0.08), s * (1 + infl * 0.10 - pulse * 0.04));
  // trachea
  ctx.fillStyle = C.cyan;
  rr(-16, -180, 32, 110, 12); ctx.fill();
  ctx.strokeStyle = C.ink; ctx.lineWidth = 6; ctx.stroke();
  for (let i = 0; i < 4; i++) {
    ctx.beginPath(); ctx.moveTo(-14, -155 + i * 20); ctx.lineTo(14, -155 + i * 20); ctx.stroke();
  }
  // left & right bronchi
  ctx.lineWidth = 18; ctx.strokeStyle = C.cyan; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(0, -82); ctx.lineTo(-78, -22); ctx.moveTo(0, -82); ctx.lineTo(78, -22); ctx.stroke();
  // lung lobes
  for (const side of [-1, 1]) {
    ctx.save();
    ctx.translate(side * 96, 18);
    ctx.fillStyle = tint;
    ctx.beginPath();
    ctx.moveTo(side * -20, -108);
    ctx.bezierCurveTo(side * 68, -110, side * 116, -34, side * 108, 66);
    ctx.bezierCurveTo(side * 100, 148, side * 10, 152, side * -38, 126);
    ctx.bezierCurveTo(side * -64, 112, side * -56, -78, side * -20, -108);
    ctx.closePath(); ctx.fill();
    ctx.lineWidth = 8; ctx.strokeStyle = C.ink; ctx.stroke();
    // flat highlight
    ctx.fillStyle = 'rgba(255,255,255,0.22)';
    ell(side * 20, -34, 24, 52, side * -0.18); ctx.fill();
    ctx.restore();
  }
  ctx.restore();
}

function drawDiaphragm(cx, cy, w, arch = 0, red = false) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.fillStyle = red ? C.red : C.pink;
  ctx.strokeStyle = C.ink;
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.moveTo(-w / 2, 34);
  ctx.quadraticCurveTo(0, -78 + arch * 70, w / 2, 34);
  ctx.quadraticCurveTo(0, -18 + arch * 55, -w / 2, 34);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}

function drawVessel(t, co2Amt = 0) {
  // flat blood vessel wall
  ctx.fillStyle = '#521118';
  ctx.fillRect(-300, -300, W + 600, H + 600);
  // upper and lower vessel walls
  ctx.fillStyle = '#8F1D2C';
  ctx.fillRect(-300, -300, W + 600, 620);
  ctx.fillRect(-300, 1340, W + 600, 880);
  ctx.fillStyle = '#B8283A';
  ctx.fillRect(-300, 290, W + 600, 42);
  ctx.fillRect(-300, 1318, W + 600, 42);
  // inner shadow strips
  ctx.fillStyle = '#3B0B11';
  ctx.fillRect(-300, 332, W + 600, 30);
  ctx.fillRect(-300, 1288, W + 600, 30);
  // red blood cells flowing left-to-right
  const cellColor = co2Amt > 0.5 ? '#A62231' : '#E63946';
  const cellHi = co2Amt > 0.5 ? '#C44553' : '#FF6B78';
  for (let i = 0; i < 12; i++) {
    const x = ((i * 210 + t * (260 - co2Amt * 70)) % (W + 460)) - 230;
    const y = 460 + (i % 4) * 215 + Math.sin(t * 2.4 + i) * 34;
    const r = 46 + (i % 3) * 14;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(Math.sin(t * 1.5 + i) * 0.25);
    ctx.fillStyle = cellColor;
    ell(0, 0, r * 1.25, r * 0.85, 0); ctx.fill();
    ctx.strokeStyle = C.ink; ctx.lineWidth = 5; ctx.stroke();
    ctx.fillStyle = '#6E141E';
    ell(0, 0, r * 0.55, r * 0.34, 0); ctx.fill();
    ctx.fillStyle = cellHi;
    ell(-r * 0.42, -r * 0.32, r * 0.28, r * 0.14, -0.35); ctx.fill();
    ctx.restore();
  }
  // CO2 bubbles rising as co2Amt increases
  const count = Math.floor(co2Amt * 22);
  for (let i = 0; i < count; i++) {
    const bx = ((i * 173 + t * (90 + (i % 3) * 25)) % (W + 200)) - 100;
    const by = 400 + ((rnd(i * 13) * 860 - t * 35) % 860 + 860) % 860;
    const br = 22 + (i % 4) * 11;
    ctx.save();
    ctx.fillStyle = C.cyan;
    circle(bx, by, br); ctx.fill();
    ctx.strokeStyle = C.ink; ctx.lineWidth = 4; ctx.stroke();
    ctx.fillStyle = C.white;
    circle(bx - br * 0.3, by - br * 0.3, br * 0.24); ctx.fill();
    ctx.restore();
  }
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // ── 1 · HOOK: big inhale, hold breath, brain fights back ────────────────
  {
    const st = cut(0), fight = Wd('fights', 0) - st;
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero close-up, big inhale, 3 MIN pill',
      draw(lt) {
        K.room();
        const hold = eo(seg(lt, 0.1, 0.9));
        const shocked = lt > fight - 0.1;
        const shake = shocked ? Math.sin(lt * 55) * 4 * Math.max(0, 1 - (lt - fight) * 1.5) : 0;
        K.man({
          x: 540 + shake, y: 1200, s: 1.72,
          arm: K.armPose(K.ARM.down, K.ARM.hip, hold * 0.4),
          eyes: 'wide', mouth: shocked ? 'o' : 'flat', brow: shocked ? 1 : hold * 0.6
        });
        K.pill('3 MINUTES', 540, 290, 56, C.red, C.white, eob(seg(lt, 0.15, 0.45)));
        K.shockLines(540, 580, 320, shocked ? clamp((lt - fight + 0.1) * 4) : 0);
      } });
    cue(st + 0.15, 'pop', { gain: 0.6 });
    cue(st + fight, 'boing', { gain: 0.5 });
  }

  // ── 2 · FIRST 30 SECONDS: stopwatch counts 0:00 -> 0:30 ─────────────────
  {
    const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 760], zoom: 0.05, note: 'room, hero holding breath, timer 0:00 to 0:30',
      draw(lt, d) {
        K.room();
        K.man({ x: 340, y: 1120, s: 1.24, eyes: 'n', mouth: 'flat', brow: 0.15 });
        const prog = clamp(lt / Math.max(0.1, d * 0.85));
        const secs = Math.round(prog * 30);
        K.stopwatch(800, 560, 0.78, prog * Math.PI);
        K.pill(`0:${String(secs).padStart(2, '0')}`, 800, 810, 62, C.yellow, C.ink, eob(seg(lt, 0, 0.28)));
      } });
    cue(st, 'whoosh');
    for (let k = 0; k < 5; k++) cue(st + 0.4 + k * 0.55, 'tock', { gain: 0.35 });
  }

  // ── 3 · LUNGS FULL & OXYGENATED BLOOD ───────────────────────────────────
  {
    const st = cut(2), blood = Wd('blood', 2) - st - 0.1;
    add({ id: 'S03', at: st, cam: [540, 820], zoom: 0.1, note: 'x-ray lungs full, then oxygen pill',
      draw(lt, d, t) {
        K.xray(t);
        const infl = 0.85 + Math.sin(lt * 3.5) * 0.08;
        drawLungs(540, 760, 1.75, infl, C.pink);
        K.tag('LUNGS: FULL', 790, 420, 650, 610, 44, eob(seg(lt, 0.15, 0.4)));
        if (lt > blood) {
          K.pill('OXYGEN ✓', 540, 1080, 58, C.cyan, C.ink, eob(seg(lt, blood, blood + 0.25)));
        }
      } });
    cue(st, 'whoosh');
    cue(st + 0.2, 'pop', { gain: 0.5 });
    cue(st + blood, 'sparkle', { dur: 0.8, gain: 0.5 });
  }

  // ── 4 · MINUTE 1: CARBON DIOXIDE FLOODS BLOODSTREAM ─────────────────────
  {
    const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 820], zoom: 0.06, note: 'blood vessel filling with CO2 bubbles',
      draw(lt, d, t) {
        const co2 = eio(seg(lt, 0.1, d * 0.85));
        drawVessel(t, co2);
        K.pill('1 MINUTE', 290, 270, 46, C.yellow, C.ink, eob(seg(lt, 0, 0.25)));
        K.pill('CO₂ ↑', 790, 270, 52, C.cyan, C.ink, eob(seg(lt, 0.25, 0.5)));
      } });
    cue(st, 'whoosh');
    cue(st + 0.15, 'bubbles', { dur: 2.8, gain: 0.6 });
  }

  // ── 5 · PANIC TRIGGER: CO2 ALARM (NOT MISSING OXYGEN) ───────────────────
  {
    const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 820], zoom: 0.09, note: 'x-ray hero with pulsing red CO2 alarm',
      draw(lt, d, t) {
        K.xray(t);
        const pulse = 0.5 + 0.5 * Math.sin(lt * 10);
        K.man({ x: 540, y: 1120, s: 1.48, xray: true, eyes: 'wide', mouth: 'o', brow: 1 });
        // pulsing red alarm ring on chest
        ctx.save();
        ctx.strokeStyle = C.red;
        ctx.lineWidth = 14 + pulse * 10;
        ctx.globalAlpha = 0.45 + pulse * 0.55;
        circle(540, 960, 128 + pulse * 30); ctx.stroke();
        ctx.restore();
        K.pill('CO₂ ALARM', 540, 320, 60, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
        K.pill('NOT MISSING O₂', 540, 1170, 42, C.yellow, C.ink, eob(seg(lt, 0.55, 0.85)));
      } });
    cue(st, 'whoosh');
    cue(st + 0.15, 'alarm', { dur: 2.6, gain: 0.5 });
  }

  // ── 6 · MINUTE 2: DIAPHRAGM SPASMS ──────────────────────────────────────
  {
    const st = cut(5);
    const P = 0.65;
    add({ id: 'S06', at: st, cam: [540, 780], zoom: 0.07, note: 'lungs + diaphragm twitching',
      draw(lt, d, t) {
        K.xray(t);
        const c = lt < 0.25 ? 0 : ((lt - 0.25) % P);
        const spasm = lt < 0.25 ? 0 : Math.exp(-c * 12);
        drawLungs(540, 640, 1.55, 0.6, C.pink, spasm, spasm * 22);
        drawDiaphragm(540, 960 + spasm * 28, 560, spasm, spasm > 0.35);
        K.pill('2 MINUTES', 540, 290, 50, C.yellow, C.ink, eob(seg(lt, 0, 0.25)));
        K.tag('DIAPHRAGM SPASM', 770, 1090, 560, 960, 40, eob(seg(lt, 0.35, 0.6)));
      } });
    cue(st, 'whoosh');
    for (let k = 0; st + 0.25 + k * P < cut(6); k++) cue(st + 0.25 + k * P, 'thud', { gain: 0.45 });
  }

  // ── 7 · HEART SLOWS DOWN TO SAVE OXYGEN ─────────────────────────────────
  {
    const st = cut(6), end = cut(7);
    const beats = [];
    let bt = 0.15, gap = 0.5;
    while (st + bt < end) { beats.push(bt); bt += gap; gap = Math.min(1.05, gap * 1.18); }
    add({ id: 'S07', at: st, cam: [540, 760], zoom: 0.08, note: 'heart beating slower and slower',
      draw(lt, d, t) {
        K.xray(t);
        let beat = 0;
        for (const b of beats) if (lt >= b) beat = Math.max(beat, Math.exp(-(lt - b) * 11));
        K.heart(540, 760, 2.25, beat);
        K.pill('HEART RATE ↓', 540, 320, 58, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
        K.pill('SAVING OXYGEN', 540, 1110, 46, C.cyan, C.ink, eob(seg(lt, 0.4, 0.7)));
      } });
    cue(st, 'whoosh');
    for (const b of beats) cue(st + b, 'thud', { gain: 0.55 });
  }

  // ── 8 · MINUTE 3: BRAIN SWITCHES YOU OFF (BLACKOUT) ─────────────────────
  {
    const st = cut(7), off = Wd('switches', 7) - st;
    add({ id: 'S08', at: st, cam: [540, 720], zoom: 0.12, note: 'eyes close, blackout on switches',
      draw(lt) {
        K.room();
        const k = eio(seg(lt, Math.max(0, off - 0.5), off + 0.5));
        K.man({ x: 540, y: 1200 + k * 70, s: 1.72, eyes: k > 0.35 ? 'closed' : 'n', mouth: 'flat', brow: -k * 0.4 });
        K.pill('3 MINUTES', 540, 290, 54, C.red, C.white, 1 - k * 0.8);
        if (k > 0.02) {
          ctx.fillStyle = `rgba(10,12,18,${clamp(k * 1.15)})`;
          ctx.fillRect(-300, -300, W + 600, H + 600);
        }
      } });
    cue(st, 'whoosh');
    cue(st + off, 'thud', { gain: 0.6 });
  }

  // ── 9 · AUTOMATIC RESTART: BREATHING RESUMES ────────────────────────────
  {
    const st = cut(8), br = Wd('breathing', 8) - st;
    add({ id: 'S09', at: st, cam: [540, 780], zoom: 0.08, note: 'from black, lungs inflate automatically',
      draw(lt, d, t) {
        const wake = eo(seg(lt, 0, 0.7));
        K.xray(t);
        const infl = lt < br ? 0.1 : 0.15 + 0.9 * (0.5 - 0.5 * Math.cos(clamp((lt - br) * 2.2) * Math.PI));
        drawLungs(540, 760, 1.75, infl, C.pink);
        K.pill('AUTO BREATH', 540, 320, 54, C.yellow, C.ink, eob(seg(lt, br - 0.1, br + 0.25)));
        if (wake < 1) {
          ctx.fillStyle = `rgba(10,12,18,${1 - wake})`;
          ctx.fillRect(-300, -300, W + 600, H + 600);
        }
      } });
    cue(st, 'whoosh');
    cue(st + br, 'sparkle', { dur: 0.9, gain: 0.5 });
  }

  // ── 10 · WARNING: NEVER TRY THIS UNDERWATER ─────────────────────────────
  {
    const st = cut(9);
    add({ id: 'S10', at: st, cam: [540, 760], zoom: 0.05, note: 'hero wags finger, warning sign',
      draw(lt) {
        K.room();
        const wag = Math.sin(lt * 10) * 0.28;
        K.man({ x: 540, y: 1210, s: 1.56, arm: K.ARM.point, finger: wag, eyes: 'wide', mouth: 'flat', brow: 0.65 });
        K.warning(540, 265, 0.92 * eob(seg(lt, 0.05, 0.35)));
        K.pill('NEVER UNDERWATER', 540, 1130, 46, C.red, C.white, eob(seg(lt, 0.4, 0.7)));
      } });
    cue(st, 'whoosh');
    cue(st + 0.1, 'slam', { gain: 0.55 });
  }

  return { shots: S, cues: CUES };
}
