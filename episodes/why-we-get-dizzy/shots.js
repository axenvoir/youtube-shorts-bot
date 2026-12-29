// WHY YOU GET DIZZY STANDING UP TOO FAST (2D Inside Out)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawVisual(cx, cy, level = 0.5, alert = false) {
  ctx.save(); ctx.translate(cx, cy);
  const w = lerp(130, 58, clamp(level));
  ctx.fillStyle = alert ? C.red : '#1E4E5F'; ctx.strokeStyle = C.cyan; ctx.lineWidth = 10;
  rr(-w, -220, w * 2, 440, 36); ctx.fill(); ctx.stroke();
  ctx.fillStyle = alert ? C.yellow : C.cyan;
  for (let i = -2; i <= 2; i++) { circle(0, i * 75, 22); ctx.fill(); }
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
        K.pill("GRAVITY PULL", 540, 290, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st + 0.12, 'pop', { gain: 0.6 }); }

  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 760], zoom: 0.07, note: 'xray intro',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.25 + 0.35 * eio(seg(lt, 0.1, d * 0.85)), false);
        K.pill("BLOOD DROPS DOWN", 540, 290, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 760], zoom: 0.08, note: 'escalation',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.45 + 0.45 * eio(seg(lt, 0.1, d * 0.85)), false);
        K.pill("BRIEF PRESSURE DIP", 540, 290, 50, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.18, 'slide', { dur: 0.8, gain: 0.4 }); }

  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 760], zoom: 0.09, note: 'peak impact',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.95, true);
        bigText("WHOA!", 540, 420, 108, C.yellow, -0.07, eob(seg(lt, 0.08, 0.3)));
        K.shockLines(540, 740, 250, clamp(1 - lt * 0.8));
        K.pill("VISION SHIMMERS", 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.1, 'slam', { gain: 0.55 }); }

  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.06, note: 'time progression',
      draw(lt, d) {
        K.room();
        K.stopwatch(540, 620, 1.0, eio(lt / Math.max(0.1, d)) * Math.PI * 1.4);
        K.pill("2 SECONDS", 540, 960, 52, C.yellow, C.ink, eob(seg(lt, 0.05, 0.3)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'tock', { gain: 0.4 }); }

  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 760], zoom: 0.08, note: 'deeper effect',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.85, true);
        K.pill("VESSELS SQUEEZE", 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 760], zoom: 0.07, note: 'myth or twist',
      draw(lt) {
        K.room();
        K.pill("DEHYDRATION LINK", 540, 560, 54, C.white, C.ink, eob(seg(lt, 0.08, 0.35)));
        K.pill('THE SCIENCE', 540, 730, 44, C.cyan, C.ink, eob(seg(lt, 0.25, 0.5)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'pop', { gain: 0.45 }); }

  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'punchy ending',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.65, arm: K.ARM.wave, eyes: 'normal', mouth: 'smile', brow: 0.1 });
        K.pill("STAND SLOWER", 540, 300, 54, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  return { shots: S, cues: CUES };
}
