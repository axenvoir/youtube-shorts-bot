// WHY AN OCTOPUS HAS 3 HEARTS AND BLUE BLOOD (Global Multi-Topic Hybrid)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawVisual(cx, cy, level = 0.5, alert = false) {
  ctx.save(); ctx.translate(cx, cy);
  const pulse = 1 + 0.1 * Math.sin(level * 12);
  ctx.scale(pulse, pulse);
  ctx.fillStyle = alert ? C.red : '#1E4E5F';
  ctx.strokeStyle = alert ? C.yellow : C.cyan; ctx.lineWidth = 10;
  circle(0, 0, 175); ctx.fill(); ctx.stroke();
  ctx.fillStyle = alert ? C.yellow : C.cyan;
  circle(0, 0, 62 + 30 * clamp(level)); ctx.fill();
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hook',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.35 + 0.3 * eio(seg(lt, 0.1, d * 0.8)), false);
        K.pill("3 HEARTS!", 540, 290, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st + 0.12, 'pop', { gain: 0.6 }); }

  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 760], zoom: 0.07, note: 'setup',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.45 + 0.25 * eio(seg(lt, 0.1, d * 0.8)), false);
        K.pill("BLUE BLOOD", 540, 290, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 760], zoom: 0.08, note: 'escalation',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.55 + 0.35 * eio(seg(lt, 0.1, d * 0.85)), false);
        K.pill("COPPER OXYGEN", 540, 290, 50, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'slide', { dur: 0.8, gain: 0.4 }); }

  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 760], zoom: 0.1, note: 'climax',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.95, true);
        bigText("3 HEARTS!", 540, 420, 108, C.yellow, -0.07, eob(seg(lt, 0.08, 0.3)));
        K.shockLines(540, 740, 250, clamp(1 - lt * 0.8));
        K.pill("1 HEART STOPS", 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.1, 'slam', { gain: 0.6 }); }

  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.07, note: 'twist',
      draw(lt, d) {
        K.room();
        K.stopwatch(540, 620, 1.0, eio(lt / Math.max(0.1, d)) * Math.PI * 1.4);
        K.pill("SWIMMING", 540, 960, 52, C.yellow, C.ink, eob(seg(lt, 0.05, 0.3)));
      } });
    cue(st, 'whoosh'); cue(st + 0.25, 'tock', { gain: 0.45 }); }

  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 760], zoom: 0.08, note: 'deep science',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.85, true);
        K.pill("PREFERS CRAWLING", 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 760], zoom: 0.07, note: 'payoff',
      draw(lt) {
        K.room();
        K.pill("9 BRAINS TOO", 540, 560, 54, C.white, C.ink, eob(seg(lt, 0.08, 0.35)));
        K.pill('GLOBAL SCIENCE', 540, 730, 44, C.cyan, C.ink, eob(seg(lt, 0.25, 0.5)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'pop', { gain: 0.45 }); }

  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'loop ending',
      draw(lt, d, t) {
        K.xray(t);
        drawVisual(540, 740, 0.4, false);
        K.pill("ALIEN BIOLOGY", 540, 300, 54, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  return { shots: S, cues: CUES };
}
