// WHAT HAPPENS IF YOU HOLD IN A SNEEZE? (2D Inside Out)
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawGauge(x, y, s, ang) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath(); ctx.arc(0, 0, 240, Math.PI, TAU); ctx.closePath();
  ctx.fillStyle = C.white; ctx.fill(); ctx.lineWidth = 10; ctx.strokeStyle = C.ink; ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, 240, Math.PI * 1.75, TAU); ctx.closePath(); ctx.fillStyle = C.red; ctx.fill();
  for (let i = 0; i <= 6; i++) {
    const a = Math.PI + i * Math.PI / 6;
    line([[Math.cos(a) * 190, Math.sin(a) * 190], [Math.cos(a) * 222, Math.sin(a) * 222]], C.ink, 8);
  }
  ctx.save(); ctx.rotate(ang); rr(-10, -196, 20, 200, 10); ctx.fillStyle = C.ink; ctx.fill(); ctx.restore();
  circle(0, 0, 26, C.ink);
  ctx.restore();
}

function drawEar(x, y, s, flip = false) {
  ctx.save(); ctx.translate(x, y); ctx.scale(flip ? -s : s, s); ctx.lineCap = 'round';
  ctx.beginPath(); ctx.arc(0, 0, 70, -Math.PI * 0.4, Math.PI * 0.55); ctx.strokeStyle = C.cyan; ctx.lineWidth = 26; ctx.stroke();
  ctx.beginPath(); ctx.arc(6, 4, 34, -Math.PI * 0.3, Math.PI * 0.5); ctx.strokeStyle = C.cyan; ctx.lineWidth = 16; ctx.stroke();
  ctx.restore();
}

function drawDice(x, y, s, rot = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  rr(-70, -70, 140, 140, 24); ctx.fillStyle = C.white; ctx.fill(); ctx.lineWidth = 8; ctx.strokeStyle = C.ink; ctx.stroke();
  for (const [dx, dy] of [[-32, -32], [32, -32], [0, 0], [-32, 32], [32, 32]]) circle(dx, dy, 13, C.ink);
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // S01: hook — pinched sneeze is a pressure bomb
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero pinches nose, puffed cheeks, warning',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'wide', mouth: 'flat', brow: 1, arm: K.ARM.mouth });
        ell(435, 683, 40, 30, 'rgba(229,122,138,0.5)');
        ell(645, 683, 40, 30, 'rgba(229,122,138,0.5)');
        K.warning(880, 430, 0.8);
        K.pill('PRESSURE BOMB', 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.2, gain: 0.3 }); }

  // S02: normal sneeze blasts air out
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 760], zoom: 0.07, note: 'ACHOO! air particles blast out',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'closed', mouth: 'o', brow: 0.2 });
        for (let i = 0; i < 6; i++) {
          const tr = (lt * 420 + i * 70) % 420;
          circle(560 + tr, 760 + i * 18 + tr * 0.25, 12, C.cyan);
        }
        K.speedLines(560, 760, 0.7);
        bigText('ACHOO!', 800, 480, 90, C.yellow, -0.1, eob(seg(lt, 0.1, 0.4)));
      } });
    cue(st, 'whoosh'); cue(st + 0.1, 'zip', { gain: 0.5 }); }

  // S03: pinched shut, nowhere to go
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 760], zoom: 0.07, note: 'air bounces back, red X at the exit',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'wide', mouth: 'flat', brow: 1, arm: K.ARM.mouth });
        for (let i = 0; i < 5; i++) {
          circle(560 + i * 8 + Math.sin(lt * 6 + i) * 30, 760 + i * 14, 12, C.cyan);
        }
        K.redX(720, 800, 0.5, seg(lt, 0.3, 0.5));
        K.pill('NOWHERE TO GO', 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.35, 'thud', { gain: 0.4 }); }

  // S04: pressure multiplies up to 20x
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 780], zoom: 0.08, note: 'pressure gauge needle swings into red zone',
      draw(lt, d, t) {
        K.xray(t);
        drawGauge(540, 820, 1.15, lerp(-1.4, 1.45, eio(seg(lt, 0.2, d * 0.8))));
        if (lt > d * 0.6) K.warning(880, 560, 0.7);
        K.pill('20x PRESSURE', 540, 300, 54, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 2.0, gain: 0.4 }); cue(st + 0.9, 'slam', { gain: 0.4 }); }

  // S05: shockwave slams the ears from inside
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 760], zoom: 0.07, note: 'x-ray head, red rings from throat to ears',
      draw(lt, d, t) {
        K.xray(t);
        ell(540, 700, 260, 300, C.xnavy); ctx.lineWidth = 8; ctx.strokeStyle = C.cyan; ctx.stroke();
        drawEar(250, 700, 1.2, true);
        drawEar(830, 700, 1.2, false);
        for (let k = 0; k < 3; k++) {
          const r = (lt * 260 + k * 90) % 300;
          ctx.globalAlpha = 1 - r / 300;
          ctx.beginPath(); ctx.arc(540, 950, r, 0, TAU);
          ctx.strokeStyle = C.red; ctx.lineWidth = 12; ctx.stroke();
        }
        ctx.globalAlpha = 1;
        K.pill('EAR SLAM', 540, 300, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'thud', { gain: 0.5 }); cue(st + 0.5, 'heartbeat', { gain: 0.4 }); }

  // S06: most get away with it — why gamble?
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 760], zoom: 0.06, note: 'hero smirks and wags finger, dice roll',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.6, eyes: 'n', mouth: 'smirk', smirk: true, arm: K.ARM.point, finger: Math.sin(lt * 11) * 0.35 });
        drawDice(850, 620, 1.0, Math.sin(lt * 2) * 0.2);
        K.pill('WHY GAMBLE?', 540, 290, 52, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.25, 'boing', { gain: 0.4 }); }

  // S07: rare documented throat rupture
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 780], zoom: 0.07, note: 'x-ray throat tube with warning, case report tag',
      draw(lt, d, t) {
        K.xray(t);
        ctx.lineCap = 'round';
        line([[540, 480], [540, 1000]], C.pinkDark, 150);
        line([[540, 480], [540, 1000]], C.pink, 120);
        K.warning(540, 740, 1.1);
        K.tag('CASE REPORT', 850, 520, 640, 700, 40, seg(lt, 0.5, 0.8));
        K.pill('RARE: THROAT TEAR', 540, 300, 46, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'slam', { gain: 0.45 }); }

  // S08: let it fly into your elbow
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'hero sneezes into raised left elbow',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.6, eyes: 'closed', mouth: 'o', look: -1, armL: K.ARM.mouth });
        for (let i = 0; i < 5; i++) {
          const u = (lt * 1.2 + i * 0.2) % 1;
          circle(lerp(520, 260, u), lerp(790, 1060, u), 11, C.cyan);
        }
        K.pill('ELBOW IT', 540, 290, 54, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'zip', { gain: 0.4 }); cue(st + 0.6, 'sparkle', { dur: 0.8, gain: 0.4 }); }

  return { shots: S, cues: CUES };
}
