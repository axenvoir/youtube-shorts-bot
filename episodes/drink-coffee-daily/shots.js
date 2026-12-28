// WHAT HAPPENS IF YOU DRINK COFFEE EVERY DAY? (2D Inside Out)
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawMug(x, y, s, steam = 0) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  rr(-70, -60, 140, 130, 16); ctx.fillStyle = C.white; ctx.fill(); ctx.lineWidth = 8; ctx.strokeStyle = C.ink; ctx.stroke();
  ctx.beginPath(); ctx.arc(88, 5, 36, -Math.PI / 2, Math.PI / 2); ctx.strokeStyle = C.ink; ctx.lineWidth = 14; ctx.stroke();
  rr(-58, -48, 116, 26, 10); ctx.fillStyle = C.pot; ctx.fill();
  if (steam > 0) {
    ctx.globalAlpha = 0.6 * steam;
    for (const sx of [-24, 12]) line([[sx, -80], [sx + 10, -116], [sx - 6, -152]], C.cyan, 9);
    ctx.globalAlpha = 1;
  }
  ctx.restore();
}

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

function hexPath(r) {
  ctx.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = i * TAU / 6 - Math.PI / 2;
    const px = Math.cos(a) * r, py = Math.sin(a) * r;
    i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
  }
  ctx.closePath();
}

function drawHex(x, y, r) {
  ctx.save(); ctx.translate(x, y);
  hexPath(r); ctx.fillStyle = C.cyan; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = C.xnavy; ctx.stroke();
  ctx.restore();
}

function drawSlot(x, y, s, filled = 0) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.lineCap = 'round';
  line([[-40, -50], [-40, 30], [40, 30], [40, -50]], C.cyan, 20);
  if (filled === 1) circle(0, -6, 26, C.yellow);
  if (filled === 2) { hexPath(28); ctx.fillStyle = C.cyan; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = C.xnavy; ctx.stroke(); }
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // S01: hook — coffee is fake energy
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero sips coffee, fake energy hook',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'wide', mouth: 'smile', brow: 0.6, arm: K.ARM.mouth,
          holding: (hx, hy) => drawMug(hx, hy, 0.75, 1) });
        K.pill('FAKE ENERGY', 540, 290, 54, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'pop', { gain: 0.5 }); }

  // S02: adenosine builds up in the brain
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 760], zoom: 0.07, note: 'x-ray brain, yellow adenosine dots accumulate',
      draw(lt, d, t) {
        K.xray(t);
        drawBrain(540, 720, 1.75);
        const n = Math.min(10, Math.floor(lt * 3) + 2);
        for (let i = 0; i < n; i++) circle(380 + rnd(i) * 320, 560 + rnd(i + 7) * 300, 18, C.yellow);
        K.pill('ADENOSINE BUILDS', 540, 300, 48, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'bubbles', { dur: 1.8, gain: 0.35 }); }

  // S03: adenosine docks into sleep receptors
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 780], zoom: 0.07, note: 'yellow dots dock into cyan receptor slots',
      draw(lt, d, t) {
        K.xray(t);
        for (let i = 0; i < 3; i++) {
          const x = 330 + i * 210;
          const u = eio(seg(lt, 0.2 + i * 0.35, 1.1 + i * 0.35));
          drawSlot(x, 760, 1.3, u > 0.98 ? 1 : 0);
          if (u < 1) circle(x, lerp(420, 754, u), 24, C.yellow);
        }
        K.pill('SLEEP SIGNAL', 540, 300, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.5, 'plop', { gain: 0.5 }); cue(st + 0.9, 'plop', { gain: 0.5 }); cue(st + 1.3, 'plop', { gain: 0.5 }); }

  // S04: caffeine parks in the spots first
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 780], zoom: 0.07, note: 'cyan caffeine hexagons park, yellow dots bounce off',
      draw(lt, d, t) {
        K.xray(t);
        for (let i = 0; i < 3; i++) {
          const x = 330 + i * 210;
          const u = eio(seg(lt, 0.1 + i * 0.2, 0.7 + i * 0.2));
          drawSlot(x, 760, 1.3, u > 0.95 ? 2 : 0);
          if (u < 1) drawHex(x, lerp(400, 754, u), 26);
          circle(x + 46, 560 + Math.sin(lt * 4 + i) * 20, 20, C.yellow);
        }
        K.pill('CAFFEINE BLOCKS', 540, 300, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.35, 'pop', { gain: 0.5 }); cue(st + 0.6, 'pop', { gain: 0.5 }); cue(st + 0.85, 'pop', { gain: 0.5 }); }

  // S05: blocked, but adenosine keeps piling up
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.07, note: 'caffeine parked, yellow stack grows above',
      draw(lt, d, t) {
        K.xray(t);
        for (let i = 0; i < 3; i++) drawSlot(330 + i * 210, 760, 1.3, 2);
        const n = Math.min(12, 3 + Math.floor(lt * 3));
        for (let i = 0; i < n; i++) circle(360 + (i % 4) * 120, 620 - Math.floor(i / 4) * 54, 20, C.yellow);
        K.pill('STILL PILING UP', 540, 300, 48, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'bubbles', { dur: 1.6, gain: 0.35 }); }

  // S06: caffeine wears off, the backlog hits
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 780], zoom: 0.08, note: 'hexagons leave, yellow flood docks all at once',
      draw(lt, d, t) {
        K.xray(t);
        for (let i = 0; i < 3; i++) {
          const x = 330 + i * 210;
          const docked = lt > 1.0 + i * 0.15;
          drawSlot(x, 760, 1.3, docked ? 1 : 2);
          if (!docked) {
            const u = eio(seg(lt, 0.5 + i * 0.15, 1.0 + i * 0.15));
            circle(x, lerp(480, 754, u), 24, C.yellow);
          }
        }
        K.pill('THE CRASH', 540, 300, 54, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.6, gain: 0.4 }); cue(st + 1.2, 'thud', { gain: 0.45 }); }

  // S07: daily drinkers need more each week
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 780], zoom: 0.06, note: 'mug count grows on a shelf line',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.5, eyes: 'n', mouth: 'flat', brow: 0.2 });
        line([[160, 1060], [920, 1060]], C.ink, 10);
        const n = 1 + Math.min(3, Math.floor(lt / 0.8));
        for (let i = 0; i < n; i++) drawMug(250 + i * 200, 980, 0.85, 0.6);
        K.pill('MORE EACH WEEK', 540, 290, 48, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.8, 'tock', { gain: 0.4 }); cue(st + 1.6, 'tock', { gain: 0.4 }); cue(st + 2.4, 'tock', { gain: 0.4 }); }

  // S08: brain grows extra receptors — tolerance
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 780], zoom: 0.06, note: 'extra receptor slots appear, red X on one cup',
      draw(lt, d, t) {
        K.xray(t);
        const spots = [[330, 700], [540, 700], [750, 700], [330, 920], [540, 920], [750, 920]];
        const n = 3 + Math.min(3, Math.floor(lt / 0.7));
        for (let i = 0; i < n; i++) drawSlot(spots[i][0], spots[i][1], 1.1, 0);
        drawMug(880, 430, 0.6, 0);
        K.redX(880, 430, 0.45, seg(lt, 1.0, 1.3));
        K.pill('TOLERANCE', 540, 300, 54, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.7, 'boing', { gain: 0.35 }); cue(st + 1.1, 'slam', { gain: 0.35 }); }

  return { shots: S, cues: CUES };
}
