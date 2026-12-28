// WHAT HAPPENS IF YOU EAT SUPER SPICY FOOD? (2D Inside Out)
import { ctx, C, W, H, TAU, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, line, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawChili(x, y, s, rot = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s);
  ctx.beginPath(); ctx.moveTo(-70, -20);
  ctx.quadraticCurveTo(0, 60, 80, 10);
  ctx.quadraticCurveTo(30, 90, -60, 40);
  ctx.closePath(); ctx.fillStyle = C.red; ctx.fill();
  ctx.lineWidth = 6; ctx.strokeStyle = C.ink; ctx.stroke();
  rr(-88, -36, 28, 24, 8); ctx.fillStyle = C.leaf; ctx.fill(); ctx.stroke();
  ell(-20, 8, 22, 8, C.pinkLight, 0.4);
  ctx.restore();
}

function drawTongue(y, t) {
  ctx.lineCap = 'round';
  const band = () => { ctx.beginPath(); for (let x = -150; x <= 1230; x += 20) { const yy = y + Math.sin(x * 0.005 + t * 0.6) * 14; x === -150 ? ctx.moveTo(x, yy) : ctx.lineTo(x, yy); } };
  band(); ctx.strokeStyle = C.pinkDark; ctx.lineWidth = 250; ctx.stroke();
  band(); ctx.strokeStyle = C.pink; ctx.lineWidth = 220; ctx.stroke();
  band(); ctx.strokeStyle = C.pinkLight; ctx.globalAlpha = 0.6; ctx.lineWidth = 50; ctx.stroke(); ctx.globalAlpha = 1;
}

function drawReceptor(x, y, s, glow = 0) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.lineCap = 'round';
  line([[0, 60], [0, 0]], C.cyan, 22);
  line([[0, 0], [-42, -52]], C.cyan, 22);
  line([[0, 0], [42, -52]], C.cyan, 22);
  if (glow > 0) { ctx.globalAlpha = glow; circle(0, -20, 26, C.yellow); ctx.globalAlpha = 1; }
  ctx.restore();
}

function drawGlass(x, y, s, milk = false) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  ctx.beginPath(); ctx.moveTo(-70, -110); ctx.lineTo(70, -110); ctx.lineTo(52, 110); ctx.lineTo(-52, 110); ctx.closePath();
  ctx.fillStyle = milk ? C.white : C.sky; ctx.fill();
  ctx.lineWidth = 8; ctx.strokeStyle = C.ink; ctx.stroke();
  line([[-58, -60], [58, -60]], milk ? C.gumEdge : C.cyan, 8);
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

  // S01: hook — chili at the mouth, fake fire
  { const st = cut(0);
    add({ id: 'S01', at: st, cam: [540, 760], zoom: 0.08, note: 'hero eats chili, fake fire hook',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'wide', mouth: 'o', brow: 1, arm: K.ARM.mouth,
          holding: (hx, hy) => drawChili(hx, hy, 0.8, -0.4) });
        K.pill('FAKE FIRE', 540, 290, 54, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'pop', { gain: 0.5 }); }

  // S02: capsaicin docks into heat receptors on the tongue
  { const st = cut(1);
    add({ id: 'S02', at: st, cam: [540, 780], zoom: 0.07, note: 'x-ray tongue, capsaicin plugs receptors',
      draw(lt, d, t) {
        K.xray(t);
        drawTongue(900, t);
        for (let i = 0; i < 3; i++) {
          const x = 330 + i * 210;
          const u = eio(seg(lt, 0.2 + i * 0.3, 1.1 + i * 0.3));
          drawReceptor(x, 750, 1.2, u > 0.98 ? 0.8 : 0);
          if (u < 1) { circle(x, lerp(400, 700, u), 24, C.red); ctx.lineWidth = 4; ctx.strokeStyle = C.ink; ctx.stroke(); }
        }
        K.pill('CAPSAICIN', 540, 300, 52, C.red, C.white, eob(seg(lt, 0, 0.25)));
      } });
    cue(st, 'whoosh'); cue(st + 0.2, 'slide', { dur: 1.4, gain: 0.4 }); }

  // S03: same sensor for chili and boiling water
  { const st = cut(2);
    add({ id: 'S03', at: st, cam: [540, 760], zoom: 0.06, note: 'chili + hot cup point at one heat sensor',
      draw(lt, d, t) {
        K.xray(t);
        drawReceptor(540, 780, 2.4, 0.4 + 0.4 * Math.sin(lt * 5));
        drawChili(250, 500, 1.1, -0.3);
        drawGlass(830, 500, 1.0, false);
        ctx.globalAlpha = 0.6;
        for (const sx of [800, 830, 860]) line([[sx, 360], [sx + 8, 320], [sx - 6, 280]], C.cyan, 8);
        ctx.globalAlpha = 1;
        const a = seg(lt, 0.4, 0.8);
        K.arrow(395, 640, 230, 0.73, a);
        K.arrow(685, 640, 230, 2.41, a);
        K.pill('SAME SENSOR', 540, 300, 52, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.45, 'pop', { gain: 0.5 }); }

  // S04: nerves scream fire up to the brain
  { const st = cut(3);
    add({ id: 'S04', at: st, cam: [540, 800], zoom: 0.08, note: 'x-ray body, red alarm signals race up spine',
      draw(lt, d, t) {
        K.xray(t);
        K.man({ x: 540, y: 1120, s: 1.48, xray: true, eyes: 'wide', mouth: 'o', brow: 1 });
        for (let i = 0; i < 8; i++) {
          const y = 1050 - ((lt * 380 + i * 110) % 700);
          const x = 500 + (i % 3) * 40;
          circle(x, y, 20, C.red);
        }
        K.shockLines(540, 560, 300, 0.8);
        K.pill('FIRE ALARM!', 540, 300, 52, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'alarm', { dur: 1.6, gain: 0.35 }); }

  // S05: sweat, red face, running nose
  { const st = cut(4);
    add({ id: 'S05', at: st, cam: [540, 700], zoom: 0.07, note: 'flushed face, sweat drops, nose drip',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1200, s: 1.7, eyes: 'n', mouth: 'flat', brow: 0.6 });
        ell(540, 625, 173, 190, 'rgba(214,40,57,0.22)');
        drawDrop(330 - lt * 20, 520 + lt * 30, 0.9);
        drawDrop(750 + lt * 20, 500 + lt * 30, 0.9);
        drawDrop(300 - lt * 15, 700 + lt * 25, 0.7);
        drawDrop(780 + lt * 15, 690 + lt * 25, 0.7);
        drawDrop(540, 700 + (lt * 40) % 60, 0.6);
        K.pill('SWEAT + RED FACE', 540, 290, 48, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'plop', { gain: 0.5 }); }

  // S06: twist — zero real damage
  { const st = cut(5);
    add({ id: 'S06', at: st, cam: [540, 780], zoom: 0.06, note: 'healthy tongue, big cyan check',
      draw(lt, d, t) {
        K.xray(t);
        drawTongue(900, t);
        const a = seg(lt, 0.3, 0.55);
        if (a > 0) {
          ctx.save(); ctx.translate(540, 690); ctx.scale(eob(a), eob(a)); ctx.lineCap = 'round';
          line([[-140, 10], [-30, 120], [160, -130]], C.cyan, 40);
          ctx.restore();
          K.burst(540, 690, 2, a * 0.8);
        }
        K.pill('ZERO DAMAGE', 540, 300, 54, C.cyan, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.35, 'sparkle', { dur: 1.0, gain: 0.5 }); }

  // S07: water spreads the oil
  { const st = cut(6);
    add({ id: 'S07', at: st, cam: [540, 780], zoom: 0.07, note: 'water wave spreads capsaicin dots, red X on glass',
      draw(lt, d, t) {
        K.xray(t);
        drawTongue(900, t);
        ctx.fillStyle = 'rgba(79,209,232,0.35)';
        ctx.fillRect(-300, 660, (W + 600) * seg(lt, 0, 1.2), 160);
        for (let i = 0; i < 7; i++) {
          const x = 540 + (i - 3) * (60 + lt * 90);
          circle(x, 800, 20, C.red);
        }
        drawGlass(220, 420, 0.8, false);
        K.redX(220, 420, 0.55, seg(lt, 0.5, 0.7));
        K.pill('WATER SPREADS IT', 540, 290, 48, C.red, C.white, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.15, 'slide', { dur: 1.4, gain: 0.4 }); }

  // S08: milk wins
  { const st = cut(7);
    add({ id: 'S08', at: st, cam: [540, 760], zoom: 0.05, note: 'hero sips milk, capsaicin dots wash away',
      draw(lt) {
        K.room();
        K.man({ x: 540, y: 1210, s: 1.6, eyes: 'closed', mouth: 'smile', arm: K.ARM.mouth,
          holding: (hx, hy) => drawGlass(hx, hy, 0.7, true) });
        const fade = 1 - seg(lt, 0.4, 1.2);
        if (fade > 0) {
          ctx.globalAlpha = fade;
          for (const [dx, dy] of [[430, 830], [540, 860], [650, 830]]) circle(dx, dy, 16, C.red);
          ctx.globalAlpha = 1;
        }
        K.pill('MILK WINS', 540, 290, 56, C.yellow, C.ink, eob(seg(lt, 0.1, 0.35)));
      } });
    cue(st, 'whoosh'); cue(st + 0.3, 'sparkle', { dur: 1.2, gain: 0.5 }); }

  return { shots: S, cues: CUES };
}
