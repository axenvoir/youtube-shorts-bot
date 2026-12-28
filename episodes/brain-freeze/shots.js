// WHAT ACTUALLY HAPPENS DURING BRAIN FREEZE? (2D Inside Out)
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawBrain(cx, cy, s, tint = C.pink, pulse = 0) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(s * (1 + pulse * 0.06), s * (1 + pulse * 0.06));
  ctx.fillStyle = tint;
  ctx.strokeStyle = C.ink;
  ctx.lineWidth = 8;
  for (const [ox, oy, rx, ry] of [[-55, -20, 72, 62], [55, -20, 72, 62], [-35, 32, 60, 48], [35, 32, 60, 48], [0, -40, 58, 48]]) {
    ell(ox, oy, rx, ry, 0); ctx.fill(); ctx.stroke();
  }
  ctx.fillStyle = 'rgba(255,255,255,0.22)';
  ell(-48, -42, 24, 14, -0.3); ctx.fill();
  ctx.restore();
}

function drawCone(x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath(); ctx.moveTo(-52, 0); ctx.lineTo(52, 0); ctx.lineTo(0, 150); ctx.closePath();
  ctx.fillStyle = C.pot; ctx.fill(); ctx.lineWidth = 7; ctx.strokeStyle = C.ink; ctx.stroke();
  circle(0, -34, 62, C.pinkLight); ctx.lineWidth = 7; ctx.stroke();
  circle(-20, -52, 14, C.white);
  ctx.restore();
}

function drawSnowflake(x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.lineCap = 'round';
  for (let i = 0; i < 6; i++) {
    ctx.save(); ctx.rotate(i * TAU / 6);
    line([[0, 0], [0, -90]], C.cyan, 12);
    line([[0, -52], [-22, -74]], C.cyan, 9);
    line([[0, -52], [22, -74]], C.cyan, 9);
    ctx.restore();
  }
  ctx.restore();
}

function drawPalate(y) {
  ctx.beginPath(); ctx.moveTo(140, y + 160);
  ctx.quadraticCurveTo(540, y - 220, 940, y + 160);
  ctx.lineTo(940, y + 260); ctx.quadraticCurveTo(540, y - 60, 140, y + 260); ctx.closePath();
  ctx.fillStyle = C.pink; ctx.fill(); ctx.lineWidth = 8; ctx.strokeStyle = C.pinkDark; ctx.stroke();
  for (let i = 0; i < 4; i++) {
    const rx = 390 + i * 100;
    line([[rx, y + 20], [rx + 20, y + 70]], C.pinkDark, 10);
  }
}

function drawVessel(x, y, len, w) {
  ctx.lineCap = 'round';
  line([[x - len / 2, y], [x + len / 2, y]], C.pinkDark, w + 24);
  line([[x - len / 2, y], [x + len / 2, y]], C.red, w);
  line([[x - len / 2, y], [x + len / 2, y]], C.pinkLight, Math.max(6, w * 0.25));
}

function drawNerve(x, y, s, pulse = 0) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.lineCap = 'round';
  line([[0, 120], [0, 0]], C.cyan, 20);
  for (const [ex, ey] of [[-150, -140], [0, -180], [150, -120]]) {
    line([[0, 0], [ex * 0.5, ey * 0.5], [ex, ey]], C.cyan, 16);
    if (pulse > 0) circle(ex, ey, 16 + pulse * 10, C.yellow);
  }
  circle(0, 0, 24, C.cyan);
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // S01: hook — ice cream stab of pain
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero eats ice cream, shock lines',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'wide', mouth: 'o', brow: 1, arm: K.ARM.mouth,
          holding: (hx, hy) => drawCone(hx, hy, 0.8) });
        K.shockLines(540, 560, 320, 0.9);
        K.pill('BRAIN FREEZE', 540, 290, 52, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'pop', { gain: 0.5 }); }

  // S02: brain is not freezing
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 760], zoom: 0.06, note: 'x-ray brain fine, red X on snowflake',
      draw(lt, d, t) {
        K.xray(t);
        drawBrain(540, 720, 1.75);
        drawSnowflake(850, 480, 1.1);
        K.redX(850, 480, 0.5, seg(lt, 0.4, 0.6));
        K.pill('NOT FREEZING', 540, 300, 52, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.45, 'slam', { gain: 0.35 }); }

  // S03: ice hits the roof of the mouth
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 760], zoom: 0.07, note: 'palate macro, cold hits from the cone',
      draw(lt, d, t) {
        K.xray(t);
        drawPalate(620);
        drawCone(540, 940, 1.0);
        for (let i = 0; i < 3; i++) {
          const y = 880 - ((lt * 160 + i * 50) % 160);
          circle(500 + i * 40, y, 12, C.cyan);
        }
        K.burst(540, 760, 2.2, 0.5 + 0.5 * Math.sin(lt * 6));
        K.pill('ICE ON THE ROOF', 540, 300, 48, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'plop', { gain: 0.5 }); }

  // S04: vessels clamp shut then burst open
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 760], zoom: 0.08, note: 'vessel narrows then bursts wide',
      draw(lt, d, t) {
        K.xray(t);
        const w = lt < d * 0.45
          ? lerp(120, 26, eio(seg(lt, 0, d * 0.45)))
          : lerp(26, 170, eo(seg(lt, d * 0.45, d * 0.75)));
        drawVessel(540, 760, 760, w);
        const sc = lt < d * 0.45 ? 1 : eob(seg(lt, d * 0.45, d * 0.45 + 0.25));
        K.pill(lt < d * 0.45 ? 'CLAMP SHUT' : 'BURST OPEN', 540, 300, 52, C.red, C.white, sc);
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'thud', { gain: 0.4 }); }

  // S05: trigeminal nerve trips
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.07, note: 'cyan nerve branches fire yellow pulses',
      draw(lt, d, t) {
        K.xray(t);
        drawNerve(540, 780, 1.9, (Math.sin(lt * 5) + 1) / 2);
        K.pill('TRIGEMINAL NERVE', 540, 300, 48, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.5, gain: 0.35 }); }

  // S06: pain reported from the forehead
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 700], zoom: 0.07, note: 'hero winces, burst on forehead',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.7, eyes: 'closed', mouth: 'flat', brow: 0.8, frown: true });
        K.burst(540, 500, 2.4, 0.6 + 0.4 * Math.sin(lt * 7));
        K.pill('PAIN: FOREHEAD', 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'slam', { gain: 0.4 }); }

  // S07: feels deep inside the skull
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 760], zoom: 0.06, note: 'x-ray brain with pulsing red ring',
      draw(lt, d, t) {
        K.xray(t);
        drawBrain(540, 720, 1.75);
        ctx.globalAlpha = 0.5 + 0.4 * Math.sin(lt * 5);
        ctx.beginPath(); ctx.arc(540, 720, 300 + 18 * Math.sin(lt * 5), 0, TAU);
        ctx.strokeStyle = C.red; ctx.lineWidth = 18; ctx.stroke();
        ctx.globalAlpha = 1;
        K.pill('FEELS DEEP INSIDE', 540, 300, 48, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'heartbeat', { gain: 0.5 }); }

  // S08: fix — tongue to the roof, warm it up
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'calm hero, warm waves rise to palate',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.6, eyes: 'n', mouth: 'o', brow: 0.3 });
        ctx.globalAlpha = 0.5;
        for (let i = 0; i < 3; i++) {
          const x = 440 + i * 100;
          line([[x, 900 - lt * 60], [x + 10, 850 - lt * 60], [x, 800 - lt * 60]], C.yellow, 10);
        }
        ctx.globalAlpha = 1;
        K.pill('TONGUE TO ROOF', 540, 290, 50, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'sparkle', { dur: 1.0, gain: 0.5 }); }

  return { shots: S, cues: CUES };
}
