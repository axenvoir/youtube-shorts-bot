// WHAT HAPPENS IF YOU STARE AT SCREENS ALL DAY? (2D Inside Out)
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawPhone(x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  rr(-80, -150, 160, 300, 26); ctx.fillStyle = C.ink; ctx.fill();
  rr(-66, -132, 132, 264, 14); ctx.fillStyle = C.cyan; ctx.fill();
  rr(-20, 136, 40, 8, 4); ctx.fillStyle = C.white; ctx.fill();
  ctx.restore();
}

function drawEyeBig(x, y, s, open = 1, dry = 0) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath(); ctx.ellipse(0, 0, 240, 150 * open, 0, 0, TAU); ctx.fillStyle = C.white; ctx.fill();
  ctx.lineWidth = 12; ctx.strokeStyle = C.ink; ctx.stroke();
  if (open > 0.25) {
    ctx.save();
    ctx.beginPath(); ctx.ellipse(0, 0, 240, 150 * open, 0, 0, TAU); ctx.clip();
    circle(0, 0, 86, C.cyan); circle(0, 0, 40, C.ink); circle(16, -16, 12, C.white);
    if (dry > 0) {
      ctx.globalAlpha = dry;
      for (const [dx, dy, r] of [[-140, 40, 26], [120, -50, 20], [60, 70, 16]]) circle(dx, dy, r, C.red);
      ctx.globalAlpha = 1;
    }
    ctx.restore();
  }
  ctx.restore();
}

function tearFilm(a) {
  if (a <= 0) return;
  ctx.save(); ctx.globalAlpha = a;
  ctx.beginPath(); ctx.ellipse(540, 760, 380, 250, 0, Math.PI * 1.15, Math.PI * 1.85);
  ctx.strokeStyle = C.cyan; ctx.lineWidth = 18; ctx.lineCap = 'round'; ctx.stroke();
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // S01: hook — locked on the phone, forgetting to blink
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero stares at phone, wide unblinking eyes',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.6, eyes: 'wide', mouth: 'flat', brow: 0.2, arm: K.ARM.mouth,
          holding: (hx, hy) => drawPhone(hx, hy, 0.62) });
        K.pill('SCREEN ALL DAY', 540, 290, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'pop', { gain: 0.5 }); }

  // S02: normal blink rate, 15 per minute
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 780], zoom: 0.06, note: 'macro eye blinking regularly',
      draw(lt, d, t) {
        K.xray(t);
        const open = Math.sin(lt * 4.5) > -0.92 ? 1 : 0.12;
        drawEyeBig(540, 760, 1.5, open);
        K.pill('15 BLINKS / MIN', 540, 300, 48, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.4, 'tock', { gain: 0.3 }); cue(st + 1.1, 'tock', { gain: 0.3 }); }

  // S03: locked on screen, five or fewer
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 780], zoom: 0.07, note: 'eye stays open, phone beside it',
      draw(lt, d, t) {
        K.xray(t);
        const open = Math.sin(lt * 1.2) > 0.97 ? 0.15 : 1;
        drawEyeBig(540, 760, 1.5, open);
        drawPhone(880, 520, 0.8);
        K.pill('5 OR FEWER', 540, 300, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.2, gain: 0.3 }); }

  // S04: each blink spreads a fresh tear film
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 780], zoom: 0.06, note: 'blink spreads glossy cyan film',
      draw(lt, d, t) {
        K.xray(t);
        const open = Math.sin(lt * 3) > 0 ? 1 : 0.15;
        drawEyeBig(540, 760, 1.5, open);
        tearFilm(seg(lt, 0.3, 0.8) * (0.5 + 0.5 * Math.sin(lt * 3)));
        K.pill('FRESH TEAR FILM', 540, 300, 48, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'sparkle', { dur: 1.0, gain: 0.4 }); }

  // S05: film evaporates, dry burning spots
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 780], zoom: 0.07, note: 'film fades, red dry spots appear, vapor rises',
      draw(lt, d, t) {
        K.xray(t);
        drawEyeBig(540, 760, 1.5, 1, seg(lt, 0.4, d * 0.8));
        tearFilm(1 - seg(lt, 0, 0.8));
        ctx.globalAlpha = 0.5;
        for (let i = 0; i < 3; i++) {
          const x = 420 + i * 120;
          line([[x, 560 - lt * 50], [x + 10, 510 - lt * 50], [x, 460 - lt * 50]], C.cyan, 8);
        }
        ctx.globalAlpha = 1;
        K.pill('DRY SPOTS', 540, 300, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'alarm', { dur: 1.3, gain: 0.3 }); }

  // S06: red tired eyes — but good news
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 700], zoom: 0.07, note: 'tired hero with red eye veins, good news pill',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.7, eyes: 'n', mouth: 'flat', frown: true, brow: 0.2 });
        line([[452, 612], [478, 618]], C.red, 5);
        line([[602, 612], [628, 618]], C.red, 5);
        K.pill('GOOD NEWS', 540, 290, 54, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.25, 'boing', { gain: 0.35 }); }

  // S07: blue light does not damage eyes — myth
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 740], zoom: 0.06, note: 'phone with cyan rays, red X on damage myth',
      draw(lt) {
        K.room();
        drawPhone(540, 700, 1.6);
        ctx.globalAlpha = 0.6;
        for (let i = 0; i < 5; i++) {
          const an = -Math.PI / 2 + (i - 2) * 0.5;
          line([[540 + Math.cos(an) * 270, 700 + Math.sin(an) * 270], [540 + Math.cos(an) * 410, 700 + Math.sin(an) * 410]], C.cyan, 10);
        }
        ctx.globalAlpha = 1;
        K.redX(540, 700, 1.1, seg(lt, 0.5, 0.7));
        K.pill('NO EYE DAMAGE', 540, 300, 50, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.55, 'slam', { gain: 0.5 }); }

  // S08: the 20-20-20 rule
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'relaxed hero looks far out the window',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.6, eyes: 'n', mouth: 'smile', look: 1 });
        K.tag('LOOK FAR 20s', 830, 900, 780, 480, 42, seg(lt, 0.4, 0.7));
        K.pill('20-20-20', 540, 290, 56, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.4, 'sparkle', { dur: 1.2, gain: 0.5 }); }

  return { shots: S, cues: CUES };
}
