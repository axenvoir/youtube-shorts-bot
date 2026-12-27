// WHAT HAPPENS IF YOU DRINK ONLY SEAWATER? (2D Inside Out)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawCup(cx, cy, s, saltDots = 0) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(s, s);
  ctx.fillStyle = C.cyan;
  ctx.strokeStyle = C.ink; ctx.lineWidth = 8;
  ctx.beginPath(); ctx.moveTo(-110, -130); ctx.lineTo(110, -130); ctx.lineTo(82, 130); ctx.lineTo(-82, 130); ctx.closePath();
  ctx.fill(); ctx.stroke();
  for (let i = 0; i < saltDots; i++) {
    ctx.fillStyle = C.white;
    circle(-55 + (i % 5) * 28, -80 + Math.floor(i / 5) * 32, 8); ctx.fill();
  }
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hook seawater cup',
      draw(lt) {
        K.room();
        K.man({ x: 350, y: 1140, s: 1.3, eyes: 'wide', mouth: 'o', brow: 0.8 });
        drawCup(790, 680, 1.0, 20);
        K.pill('SEAWATER', 540, 290, 56, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st + 0.15, 'pop', { gain: 0.6 }); }

  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 780], zoom: 0.08, note: 'salt overload warning',
      draw(lt, d, t) {
        K.xray(t);
        drawCup(540, 740, 1.35, 30);
        K.pill('SALT OVERLOAD', 540, 300, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 820], zoom: 0.08, note: 'xray body with salt entering',
      draw(lt, d, t) {
        K.xray(t);
        K.man({ x: 540, y: 1120, s: 1.48, xray: true, eyes: 'wide', mouth: 'o', brow: 1 });
        K.pill('ENTERS BLOOD', 540, 310, 52, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'bubbles', { dur: 1.5, gain: 0.45 }); }

  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 760], zoom: 0.09, note: 'cell shrinking / leaking water',
      draw(lt, d, t) {
        K.xray(t);
        const shrink = 1 - 0.38 * eio(seg(lt, 0.1, d * 0.85));
        ctx.fillStyle = C.pink; ctx.strokeStyle = C.ink; ctx.lineWidth = 10;
        circle(540, 760, 210 * shrink); ctx.fill(); ctx.stroke();
        K.pill('CELLS LOSE WATER', 540, 300, 46, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'slide', { dur: 1.5, gain: 0.4 }); }

  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.07, note: 'kidneys flushing',
      draw(lt, d, t) {
        K.xray(t);
        for (const s of [-1, 1]) {
          ctx.fillStyle = C.red; ctx.strokeStyle = C.ink; ctx.lineWidth = 8;
          ell(540 + s * 130, 760, 86, 128, s * 0.25); ctx.fill(); ctx.stroke();
        }
        K.pill('KIDNEYS OVERLOAD', 540, 300, 48, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.5, gain: 0.4 }); }

  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 760], zoom: 0.06, note: '1 cup in, more water out',
      draw(lt) {
        K.room();
        drawCup(330, 700, 0.85, 18);
        drawCup(750, 700, 1.12, 0);
        K.pill('1 CUP IN', 330, 960, 42, C.cyan, C.ink, 1);
        K.pill('MORE OUT!', 750, 960, 42, C.red, C.white, eob(seg(lt, 0.25, 0.5)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'thud', { gain: 0.45 }); }

  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 760], zoom: 0.08, note: 'dehydration warning',
      draw(lt) {
        K.room();
        K.warning(540, 560, 1.25 * eob(seg(lt, 0.05, 0.3)));
        K.pill('DEHYDRATION', 540, 860, 56, C.red, C.white, eob(seg(lt, 0.25, 0.5)));
      } });
    cue(st, 'whoosh'); cue(st + 0.1, 'slam', { gain: 0.5 }); }

  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'finger wag never drink',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.56, arm: K.ARM.point, finger: Math.sin(lt * 10) * 0.28, eyes: 'wide', mouth: 'flat', brow: 0.6 });
        K.pill('NEVER DRINK IT', 540, 300, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); }

  return { shots: S, cues: CUES };
}
