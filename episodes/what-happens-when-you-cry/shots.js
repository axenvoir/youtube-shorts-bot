// WHAT CRYING ACTUALLY DOES INSIDE YOUR BODY (2D Inside Out)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawVisual(cx, cy, level = 0.5, alert = false) {
  ctx.save(); ctx.translate(cx, cy);
  ctx.fillStyle = C.white; ctx.strokeStyle = C.ink; ctx.lineWidth = 10;
  ell(0, 0, 250, 145, 0); ctx.fill(); ctx.stroke();
  if (alert) {
    ctx.strokeStyle = C.red; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(-210, -15); ctx.lineTo(-115, 5); ctx.moveTo(210, 10); ctx.lineTo(120, -5); ctx.stroke();
  }
  ctx.fillStyle = alert ? C.red : C.cyan;
  circle(0, 0, 88); ctx.fill(); ctx.strokeStyle = C.ink; ctx.lineWidth = 8; ctx.stroke();
  ctx.fillStyle = C.ink; circle(0, 0, 38 + 14 * clamp(level)); ctx.fill();
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hook hero',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.65, arm: K.ARM.point, eyes: 'wide', mouth: 'o', brow: 0.9 });
        K.pill("NOT JUST WATER", 540, 290, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st + 0.12, 'pop', { gain: 0.6 }); }

  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 760], zoom: 0.07, note: 'xray intro',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.25 + 0.35 * eio(seg(lt, 0.1, d * 0.85)), false);
        K.pill("EMOTIONAL TEARS", 540, 290, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 760], zoom: 0.08, note: 'escalation',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.45 + 0.45 * eio(seg(lt, 0.1, d * 0.85)), false);
        K.pill("CALMING NERVE", 540, 290, 50, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.18, 'slide', { dur: 0.8, gain: 0.4 }); }

  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 760], zoom: 0.09, note: 'peak impact',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.95, true);
        bigText("RESET!", 540, 420, 108, C.yellow, -0.07, eob(seg(lt, 0.08, 0.3)));
        K.shockLines(540, 740, 250, clamp(1 - lt * 0.8));
        K.pill("HEART SLOWS", 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.1, 'slam', { gain: 0.55 }); }

  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.06, note: 'time progression',
      draw(lt, d) {
        K.room();
        K.stopwatch(540, 620, 1.0, eio(lt / Math.max(0.1, d)) * Math.PI * 1.4);
        K.pill("MINUTES LATER", 540, 960, 52, C.yellow, C.ink, eob(seg(lt, 0.05, 0.3)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'tock', { gain: 0.4 }); }

  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 760], zoom: 0.08, note: 'deeper effect',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.85, true);
        K.pill("OXYTOCIN BOOST", 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 760], zoom: 0.07, note: 'myth or twist',
      draw(lt) {
        K.room();
        K.pill("STRESS RELIEF", 540, 560, 54, C.white, C.ink, eob(seg(lt, 0.08, 0.35)));
        K.pill('THE SCIENCE', 540, 730, 44, C.cyan, C.ink, eob(seg(lt, 0.25, 0.5)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'pop', { gain: 0.45 }); }

  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'punchy ending',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.65, arm: K.ARM.wave, eyes: 'normal', mouth: 'smile', brow: 0.1 });
        K.pill("NATURAL RESET", 540, 300, 54, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  return { shots: S, cues: CUES };
}
