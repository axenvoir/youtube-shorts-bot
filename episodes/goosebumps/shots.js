// WHY DO YOU GET GOOSEBUMPS? (2D Inside Out)
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawSkin(y, raise, thin = 0) {
  ctx.fillStyle = C.skin; ctx.fillRect(-300, y, W + 600, 700);
  ctx.fillStyle = C.skinShade; ctx.fillRect(-300, y, W + 600, 26);
  for (let i = 0; i < 6; i++) {
    const fx = 150 + i * 160;
    ell(fx, y + 6, 34 + raise * 16, 12 + raise * 22, C.skinShade);
    ctx.save(); ctx.translate(fx, y + 4); ctx.rotate(lerp(1.15, 0, raise) * (i % 2 ? 1 : -1));
    line([[0, 0], [0, -(120 - thin * 50)]], C.hair, 10 - thin * 6);
    ctx.restore();
    line([[fx + 46, y + 120], [fx + 8, y + 16]], C.pink, 14 - raise * 4);
  }
}

function drawFurry(x, y, s, puff = 0) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath();
  for (let i = 0; i <= 24; i++) {
    const a = i / 24 * TAU;
    const r = 150 + (i % 2 ? 30 + puff * 46 : 0);
    const px = Math.cos(a) * r, py = Math.sin(a) * r * 0.85;
    i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
  }
  ctx.closePath(); ctx.fillStyle = C.hair; ctx.fill();
  circle(0, 0, 150, C.hairHi);
  for (const sd of [-1, 1]) { circle(sd * 46, -20, 16, C.white); circle(sd * 46, -20, 8, C.ink); }
  ell(0, 34, 20, 12, C.ink);
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // S01: hook — leftover superpower
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero shivers with shock lines',
      draw(lt) {
        K.room();
        K.man({ x: 540 + Math.sin(lt * 26) * 4, y: 1210, s: 1.6, eyes: 'wide', mouth: 'o', brow: 0.8 });
        K.shockLines(540, 560, 300, 0.7);
        K.pill('GOOSEBUMPS', 540, 290, 52, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'boing', { gain: 0.4 }); }

  // S02: adrenaline jolt races through the body
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 800], zoom: 0.08, note: 'x-ray body, yellow adrenaline dots race up',
      draw(lt, d, t) {
        K.xray(t);
        K.man({ x: 540, y: 1120, s: 1.48, xray: true, eyes: 'wide', mouth: 'o', brow: 0.8 });
        for (let i = 0; i < 8; i++) {
          const y = 1050 - ((lt * 360 + i * 110) % 720);
          const x = 440 + (i % 3) * 100;
          circle(x, y, 20, C.yellow);
        }
        K.pill('ADRENALINE JOLT', 540, 300, 48, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'slide', { dur: 1.4, gain: 0.4 }); }

  // S03: tiny muscles attached to every hair
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 860], zoom: 0.07, note: 'skin macro, tag points at arrector pili muscle',
      draw(lt, d, t) {
        K.xray(t);
        drawSkin(880, 0.15);
        K.tag('TINY MUSCLE', 800, 560, 660, 950, 44, seg(lt, 0.3, 0.6));
        K.pill('EVERY HAIR', 540, 300, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.4, 'pop', { gain: 0.5 }); }

  // S04: hair stands up, skin bumps
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 860], zoom: 0.08, note: 'hairs rotate upright, bumps swell',
      draw(lt, d, t) {
        K.xray(t);
        drawSkin(880, eio(seg(lt, 0.2, 1.2)));
        K.burst(540, 700, 1.6, seg(lt, 1.0, 1.3));
        K.pill('HAIR UP', 540, 300, 54, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.9, 'boing', { gain: 0.5 }); }

  // S05: raised fur traps warm air
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 780], zoom: 0.06, note: 'furry animal with warm yellow air halo',
      draw(lt) {
        K.room();
        ell(540, 760, 330, 290, 'rgba(255,212,59,0.4)');
        drawFurry(540, 760, 1.5, 0.6);
        K.pill('TRAPS WARM AIR', 540, 300, 50, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'sparkle', { dur: 1.0, gain: 0.4 }); }

  // S06: scared, puffed fur looks bigger
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 780], zoom: 0.07, note: 'furry animal puffs up with shock lines',
      draw(lt) {
        K.room();
        const puff = 0.6 + 0.4 * Math.sin(lt * 3);
        drawFurry(540, 760, 1.5 * (1 + 0.12 * Math.sin(lt * 3)), puff);
        K.shockLines(540, 560, 340, 0.8);
        K.pill('LOOK BIGGER', 540, 300, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'thud', { gain: 0.4 }); }

  // S07: human hair too thin to trap anything
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 860], zoom: 0.06, note: 'thin sparse hairs, red X on the trick',
      draw(lt, d, t) {
        K.xray(t);
        drawSkin(880, 0.9, 1);
        K.redX(540, 700, 0.9, seg(lt, 0.5, 0.7));
        K.pill('TOO THIN NOW', 540, 300, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.55, 'slam', { gain: 0.35 }); }

  // S08: your inner caveman trying to help
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'hero smirks and points, tiny ancestor cameo',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.6, eyes: 'n', mouth: 'smirk', smirk: true, arm: K.ARM.point, finger: Math.sin(lt * 11) * 0.35 });
        drawFurry(850, 950, 0.55, 0.3);
        K.pill('INNER CAVEMAN', 540, 290, 52, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'sparkle', { dur: 1.0, gain: 0.5 }); }

  return { shots: S, cues: CUES };
}
