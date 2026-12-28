// WHAT HAPPENS IF YOU EAT ONLY CANDY FOR A DAY? (2D Inside Out)
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawCandy(x, y, s, rot = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  ell(0, 0, 52, 36, C.red); ctx.lineWidth = 6; ctx.strokeStyle = C.ink; ctx.stroke();
  for (const sd of [-1, 1]) {
    ctx.beginPath(); ctx.moveTo(sd * 50, 0); ctx.lineTo(sd * 86, -26); ctx.lineTo(sd * 78, 0); ctx.lineTo(sd * 86, 26); ctx.closePath();
    ctx.fillStyle = C.yellow; ctx.fill(); ctx.stroke();
  }
  ell(-14, -10, 16, 8, C.pinkLight, -0.4);
  ctx.restore();
}

function drawBlood(y, t, w = 200) {
  const path = () => { ctx.beginPath(); for (let x = -150; x <= 1230; x += 20) { const yy = y + Math.sin(x * 0.006 + t * 0.7) * 16; x === -150 ? ctx.moveTo(x, yy) : ctx.lineTo(x, yy); } };
  ctx.lineCap = 'round';
  path(); ctx.strokeStyle = C.pinkDark; ctx.lineWidth = w + 26; ctx.stroke();
  path(); ctx.strokeStyle = C.red; ctx.lineWidth = w; ctx.stroke();
  path(); ctx.strokeStyle = C.pinkLight; ctx.globalAlpha = 0.5; ctx.lineWidth = w * 0.2; ctx.stroke(); ctx.globalAlpha = 1;
}

function drawSugar(x, y, s, rot = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  rr(-24, -24, 48, 48, 8); ctx.fillStyle = C.yellow; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = C.ink; ctx.stroke();
  ctx.restore();
}

function drawPancreas(x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath(); ctx.moveTo(-180, 0);
  ctx.quadraticCurveTo(-120, -70, 0, -46);
  ctx.quadraticCurveTo(140, -24, 190, 30);
  ctx.quadraticCurveTo(120, 74, 0, 58);
  ctx.quadraticCurveTo(-130, 44, -180, 0); ctx.closePath();
  ctx.fillStyle = C.pink; ctx.fill(); ctx.lineWidth = 8; ctx.strokeStyle = C.pinkDark; ctx.stroke();
  ell(-60, -14, 40, 14, C.pinkLight, -0.15);
  ctx.restore();
}

function drawCell(x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  circle(0, 0, 190, C.pinkLight); ctx.lineWidth = 10; ctx.strokeStyle = C.pinkDark; ctx.stroke();
  circle(0, 0, 60, C.pink);
  rr(-14, -190, 28, 70, 10); ctx.fillStyle = C.xnavy; ctx.fill();
  ctx.restore();
}

function drawGraph(x, y, w, h, u) {
  ctx.save(); ctx.translate(x, y);
  line([[0, -h], [0, h]], C.ink, 6);
  ctx.setLineDash([14, 12]); line([[0, 0], [w, 0]], C.cyan, 4); ctx.setLineDash([]);
  ctx.beginPath();
  for (let i = 0; i <= 60; i++) {
    const k = i / 60; if (k > u) break;
    const px = k * w;
    const py = k < 0.35 ? -Math.sin(k / 0.35 * Math.PI / 2) * h
      : k < 0.7 ? lerp(-h, h * 0.7, (k - 0.35) / 0.35)
      : lerp(h * 0.7, h * 0.2, (k - 0.7) / 0.3);
    i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
  }
  ctx.strokeStyle = C.red; ctx.lineWidth = 12; ctx.lineCap = 'round'; ctx.stroke();
  ctx.restore();
}

function drawDrop(x, y, s) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath(); ctx.moveTo(0, -36); ctx.lineTo(20, 8); ctx.arc(0, 8, 20, 0, Math.PI); ctx.lineTo(0, -36); ctx.closePath();
  ctx.fillStyle = C.cyan; ctx.fill();
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // S01: hook — candy only day
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero grins with candy, rollercoaster hook',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'wide', mouth: 'grin', brow: 0.7, arm: K.ARM.mouth,
          holding: (hx, hy) => drawCandy(hx, hy, 0.8, 0.3) });
        K.pill('CANDY ONLY DAY', 540, 290, 50, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'pop', { gain: 0.5 }); }

  // S02: sugar hits the bloodstream fast
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 800], zoom: 0.07, note: 'x-ray blood vessel, sugar cubes rush',
      draw(lt, d, t) {
        K.xray(t);
        drawBlood(820, t, 220);
        for (let i = 0; i < 7; i++) {
          const px = ((lt * 420 + i * 170) % 1300) - 100;
          drawSugar(px, 820 + Math.sin(px * 0.006 + t * 0.7) * 16, 0.8, lt * 2 + i);
        }
        K.speedLines(300, 700, 0.6);
        K.pill('SUGAR RUSH', 540, 300, 52, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'slide', { dur: 1.6, gain: 0.4 }); }

  // S03: pancreas floods insulin
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 760], zoom: 0.07, note: 'pancreas sprays cyan insulin dots',
      draw(lt, d, t) {
        K.xray(t);
        drawPancreas(540, 620, 1.5);
        for (let i = 0; i < 8; i++) {
          const u = (lt * 0.9 + i * 0.13) % 1;
          circle(380 + rnd(i) * 320, lerp(700, 1050, u), 14, C.cyan);
        }
        K.pill('INSULIN FLOOD', 540, 300, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'bubbles', { dur: 1.6, gain: 0.4 }); }

  // S04: insulin key shoves sugar into cells
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 800], zoom: 0.07, note: 'cyan key docks, sugar cubes move into cell',
      draw(lt, d, t) {
        K.xray(t);
        drawCell(540, 820, 1.25);
        const u = eio(seg(lt, 0.2, 0.8));
        const ky = lerp(480, 585, u);
        circle(540, ky, 22, C.cyan);
        line([[540, ky + 22], [540, ky + 58]], C.cyan, 12);
        for (let i = 0; i < 3; i++) {
          const v = eio(seg(lt, 1.0 + i * 0.25, 1.8 + i * 0.25));
          drawSugar(lerp(250 + i * 140, 540, v), lerp(640, 820, v), 0.7, v * 2);
        }
        K.pill('SUGAR INTO CELLS', 540, 300, 48, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.8, 'plop', { gain: 0.5 }); cue(st + 1.0, 'slide', { dur: 1.2, gain: 0.35 }); }

  // S05: overshoot drops you too low
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 780], zoom: 0.07, note: 'blood sugar graph spikes then crashes below baseline',
      draw(lt, d, t) {
        K.xray(t);
        drawGraph(180, 760, 720, 260, seg(lt, 0.1, d * 0.9));
        if (lt > d * 0.55) K.pill('TOO LOW', 700, 980, 46, C.red, C.white, eob(seg(lt, d * 0.55, d * 0.75)));
        K.pill('BLOOD SUGAR', 540, 300, 50, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.4, gain: 0.35 }); cue(st + 0.9, 'thud', { gain: 0.4 }); }

  // S06: the crash — shaky, sweaty, starving
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 760], zoom: 0.07, note: 'hero shakes with sweat drops',
      draw(lt) {
        K.room();
        K.man({ x: 540 + Math.sin(lt * 30) * 6, y: 1210, s: 1.7, eyes: 'n', mouth: 'flat', frown: true, brow: 0.2 });
        drawDrop(350 - lt * 15, 560 + lt * 25, 0.8);
        drawDrop(730 + lt * 15, 540 + lt * 25, 0.8);
        K.pill('THE CRASH', 540, 290, 54, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'alarm', { dur: 1.5, gain: 0.35 }); }

  // S07: one day will not give you diabetes — myth
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 780], zoom: 0.06, note: 'calendar 1 DAY, red X on diabetes myth',
      draw(lt) {
        K.room();
        K.calendar(540, 760, 1.0, '1', 'DAY');
        K.redX(540, 760, 1.5, seg(lt, 0.5, 0.7));
        K.pill('DIABETES? MYTH', 540, 300, 50, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'thud', { gain: 0.4 }); cue(st + 0.55, 'slam', { gain: 0.5 }); }

  // S08: ride the loop all day, feel wrecked
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'slumped hero among candy wrappers',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1230, s: 1.6, eyes: 'closed', mouth: 'flat', frown: true, brow: 0.1 });
        drawCandy(300, 1180, 0.7, 0.5);
        drawCandy(760, 1190, 0.7, -0.4);
        K.pill('FEEL WRECKED', 540, 290, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'thud', { gain: 0.35 }); }

  return { shots: S, cues: CUES };
}
