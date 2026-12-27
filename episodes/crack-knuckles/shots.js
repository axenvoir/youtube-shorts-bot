// WHAT ACTUALLY HAPPENS WHEN YOU CRACK YOUR KNUCKLES? (2D Inside Out)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawJoint(cx, cy, gap = 0, bubble = 0) {
  ctx.save();
  ctx.translate(cx, cy);
  // fluid sac
  ctx.fillStyle = '#1E4E5F';
  ell(0, 0, 210, 180 + gap * 0.4, 0); ctx.fill();
  ctx.strokeStyle = C.cyan; ctx.lineWidth = 10; ctx.stroke();
  // top bone
  ctx.fillStyle = C.white; ctx.strokeStyle = C.ink; ctx.lineWidth = 8;
  rr(-66, -340 - gap * 0.5, 132, 240, 42); ctx.fill(); ctx.stroke();
  ell(0, -100 - gap * 0.5, 92, 48, 0); ctx.fill(); ctx.stroke();
  // bottom bone
  rr(-66, 100 + gap * 0.5, 132, 240, 42); ctx.fill(); ctx.stroke();
  ell(0, 100 + gap * 0.5, 92, 48, 0); ctx.fill(); ctx.stroke();
  // gas bubble
  if (bubble > 0.02) {
    ctx.fillStyle = C.cyan;
    circle(0, 0, 58 * bubble); ctx.fill();
    ctx.strokeStyle = C.ink; ctx.lineWidth = 6; ctx.stroke();
    ctx.fillStyle = C.white;
    circle(-18 * bubble, -18 * bubble, 14 * bubble); ctx.fill();
  }
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hook hero + POP',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.68, arm: K.ARM.point, eyes: 'wide', mouth: 'o', brow: 0.9 });
        K.pill('NOT BONES!', 540, 290, 56, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st + 0.15, 'pop', { gain: 0.65 }); }

  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 780], zoom: 0.07, note: 'xray joint + synovial fluid label',
      draw(lt, d, t) {
        K.xray(t);
        drawJoint(540, 760, 0, 0);
        K.pill('SYNOVIAL FLUID', 540, 300, 48, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 780], zoom: 0.08, note: 'joint pulling apart',
      draw(lt, d, t) {
        K.xray(t);
        drawJoint(540, 760, 120 * eio(seg(lt, 0.1, d * 0.85)), 0);
        K.pill('SPACE WIDENS', 540, 300, 52, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'slide', { dur: 1.2, gain: 0.45 }); }

  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 780], zoom: 0.1, note: 'gas bubble forms fast',
      draw(lt, d, t) {
        K.xray(t);
        const b = eob(seg(lt, 0.25, 0.55));
        drawJoint(540, 760, 120, b);
        K.pill('GAS BUBBLE!', 540, 300, 56, C.cyan, C.ink, eob(seg(lt, 0.2, 0.45)));
      } });
    cue(st, 'whoosh'); cue(st + 0.25, 'pop', { gain: 0.7 }); }

  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.08, note: 'big POP burst',
      draw(lt, d, t) {
        K.xray(t);
        drawJoint(540, 760, 120, 1);
        bigText('POP!', 540, 420, 120, C.yellow, -0.1, eob(seg(lt, 0.05, 0.25)));
        K.shockLines(540, 760, 260, clamp(1 - lt * 0.8));
      } });
    cue(st, 'whoosh'); cue(st + 0.05, 'slam', { gain: 0.5 }); }

  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 760], zoom: 0.05, note: 'stopwatch 20 minutes',
      draw(lt, d) {
        K.room();
        K.stopwatch(540, 620, 1.0, eio(lt / Math.max(0.1, d)) * Math.PI * 1.4);
        K.pill('20 MINUTES', 540, 960, 60, C.yellow, C.ink, eob(seg(lt, 0, 0.25)));
      } });
    cue(st, 'whoosh'); cue(st + 0.4, 'tock', { gain: 0.4 }); }

  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 780], zoom: 0.06, note: 'bubble shrinking back',
      draw(lt, d, t) {
        K.xray(t);
        drawJoint(540, 760, 40, Math.max(0, 1 - eio(lt / Math.max(0.1, d))));
        K.pill('RECHARGING...', 540, 300, 50, C.cyan, C.ink, 1);
      } });
    cue(st, 'whoosh'); }

  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.06, note: 'arthritis myth red X',
      draw(lt) {
        K.room();
        K.pill('ARTHRITIS?', 540, 560, 74, C.white, C.ink, 1);
        if (lt > 0.7) K.redX(540, 560, lerp(1.6, 1.0, eo(seg(lt, 0.7, 0.9))), 1);
        K.pill('TOTAL MYTH', 540, 860, 56, C.red, C.white, eob(seg(lt, 0.9, 1.15)));
      } });
    cue(st, 'whoosh'); cue(st + 0.7, 'slam', { gain: 0.55 }); }

  return { shots: S, cues: CUES };
}
