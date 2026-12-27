// WHAT HAPPENS IF YOU DON'T SLEEP FOR 3 DAYS? (2D Inside Out)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawBrain(cx, cy, s, tint = C.pink, pulse = 0, flicker = false) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(s * (1 + pulse * 0.06), s * (1 + pulse * 0.06));
  ctx.fillStyle = flicker ? C.red : tint;
  ctx.strokeStyle = C.ink;
  ctx.lineWidth = 8;
  for (const [ox, oy, rx, ry] of [[-55, -20, 72, 62], [55, -20, 72, 62], [-35, 32, 60, 48], [35, 32, 60, 48], [0, -40, 58, 48]]) {
    ell(ox, oy, rx, ry, 0); ctx.fill(); ctx.stroke();
  }
  ctx.fillStyle = 'rgba(255,255,255,0.22)';
  ell(-48, -42, 24, 14, -0.3); ctx.fill();
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // S01: 72 hours awake hook
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'tired wide eyes hook',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'wide', mouth: 'flat', brow: 0.8 });
        K.pill('72 HOURS AWAKE', 540, 290, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st + 0.15, 'pop', { gain: 0.6 }); }

  // S02: 24 hours focus drop
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 780], zoom: 0.06, note: '24h clock + focus drop',
      draw(lt, d) {
        K.room();
        K.man({ x: 340, y: 1120, s: 1.24, eyes: 'n', mouth: 'flat', brow: -0.2 });
        K.stopwatch(800, 560, 0.78, eio(lt / Math.max(0.1, d)) * Math.PI * 2);
        K.pill('24 HOURS', 800, 810, 56, C.yellow, C.ink, eob(seg(lt, 0, 0.25)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'tock', { gain: 0.4 }); }

  // S03: stress hormones flood body
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 800], zoom: 0.08, note: 'x-ray stress hormone rush',
      draw(lt, d, t) {
        K.xray(t);
        K.man({ x: 540, y: 1120, s: 1.48, xray: true, eyes: 'wide', mouth: 'o', brow: 1 });
        for (let i = 0; i < 8; i++) {
          const y = 1050 - ((lt * 360 + i * 110) % 720);
          const x = 440 + (i % 3) * 100;
          ctx.fillStyle = C.red; circle(x, y, 22); ctx.fill();
          ctx.strokeStyle = C.ink; ctx.lineWidth = 4; ctx.stroke();
        }
        K.pill('STRESS HORMONES ↑', 540, 310, 48, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'bubbles', { dur: 2.0, gain: 0.45 }); }

  // S04: 48 hours microsleeps
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 760], zoom: 0.09, note: '48h blinking microsleep',
      draw(lt) {
        K.room();
        const blink = Math.sin(lt * 5.2) > 0.35;
        K.man({ x: 540, y: 1200, s: 1.68, eyes: blink ? 'closed' : 'wide', mouth: 'flat', brow: -0.3 });
        K.pill('48 HOURS', 540, 290, 56, C.yellow, C.ink, eob(seg(lt, 0, 0.25)));
        if (blink) { ctx.fillStyle = 'rgba(10,12,18,0.65)'; ctx.fillRect(-300, -300, W + 600, H + 600); }
        K.pill('MICROSLEEP', 540, 1100, 50, C.red, C.white, blink ? 1 : 0.7);
      } });
    cue(st, 'whoosh'); cue(st + 0.4, 'thud', { gain: 0.4 }); }

  // S05: unconscious while awake
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.07, note: 'xray brain flickering',
      draw(lt, d, t) {
        K.xray(t);
        const pulse = Math.abs(Math.sin(lt * 6));
        drawBrain(540, 720, 1.75, C.pink, pulse, pulse > 0.72);
        K.pill('HALF ASLEEP', 540, 320, 56, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.8, gain: 0.4 }); }

  // S06: day 3 reality mixes with dreams
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 780], zoom: 0.08, note: 'day 3 warning + dizzy stars',
      draw(lt, d, t) {
        K.xray(t);
        drawBrain(540, 720, 1.75, C.red, Math.sin(lt * 8) * 0.5 + 0.5, true);
        K.pill('DAY 3: 72H', 540, 300, 56, C.red, C.white, eob(seg(lt, 0, 0.25)));
        K.pill('DREAMS + REALITY', 540, 1090, 44, C.yellow, C.ink, eob(seg(lt, 0.35, 0.6)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'boing', { gain: 0.5 }); }

  // S07: hallucinations
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 760], zoom: 0.08, note: 'hero shocked with shock lines',
      draw(lt) {
        K.room();
        K.man({ x: 540 + Math.sin(lt * 40) * 5, y: 1200, s: 1.7, eyes: 'wide', mouth: 'o', brow: 1 });
        K.shockLines(540, 580, 320, 0.9);
        K.pill('HALLUCINATIONS', 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.1, 'slam', { gain: 0.45 }); }

  // S08: cure is sleep
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'calm closed eyes reset',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.56, eyes: 'closed', mouth: 'smile', brow: 0 });
        K.pill('SLEEP RESETS IT', 540, 310, 54, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.25, 'sparkle', { dur: 1.0, gain: 0.5 }); }

  return { shots: S, cues: CUES };
}
