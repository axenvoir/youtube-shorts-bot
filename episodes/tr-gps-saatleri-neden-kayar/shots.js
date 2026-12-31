import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  const backdrop = (t, xrayMode) => {
    if (xrayMode) {
      K.xray(t);
    } else {
      ctx.fillStyle = "#141D2E";
      ctx.fillRect(0, 0, W, H);
    }
  };

  add({
    name: 'S01', t0: cut(0),
    draw(t, lt) {
      backdrop(t, false);
      K.shockLines(540, 620, 260 + Math.sin(lt * 8) * 18, 0.55);
      circle(540, 620, 140 + eo(clamp(lt / 0.4, 0, 1)) * 30, "#38BDF8");
      bigText("EINSTEIN VE GPS!", 540, 360, 70, C.white, -0.02, 0.9 + eo(clamp(lt / 0.35, 0, 1)) * 0.12);
      K.pill("20.000 KM YÜKSEK", 540, 920, 44, "#38BDF8", C.ink, 1.0);
    }
  });
  cue(cut(0) + 0.05, 'slam');

  add({
    name: 'S02', t0: cut(1),
    draw(t, lt) {
      backdrop(t, true);
      const s = eo(clamp(lt / 0.4, 0, 1));
      K.man({ x: 540, y: 760, s: 0.95, arm: K.ARM.point, eyes: 'wide', mouth: 'o', brow: 'up' });
      K.pill("ATOM SAATLERİ", 540, 320, 46, C.cyan, C.ink, 0.85 + s * 0.15);
    }
  });
  cue(cut(1) + 0.05, 'whoosh');

  add({
    name: 'S03', t0: cut(2),
    draw(t, lt) {
      backdrop(t, false);
      const pProg = eo(clamp(lt / 0.6, 0, 1));
      K.stopwatch(540, 600, 1.35, pProg * Math.PI * 1.4);
      K.pill("ZAMAN FARKI", 540, 940, 46, C.yellow, C.ink, 1.0);
    }
  });
  cue(cut(2) + 0.06, 'tock');

  add({
    name: 'S04', t0: cut(3),
    draw(t, lt) {
      backdrop(t, true);
      const pulse = 1 + Math.sin(lt * 10) * 0.08;
      circle(540, 620, 165 * pulse, C.red);
      circle(540, 620, 105 * pulse, C.yellow);
      K.pill("GÖRELİLİK YASASI", 540, 340, 46, C.red, C.white, 1.0);
    }
  });
  cue(cut(3) + 0.05, 'pop');

  add({
    name: 'S05', t0: cut(4),
    draw(t, lt) {
      backdrop(t, false);
      K.shockLines(540, 600, 300, 0.7);
      K.redX(540, 600, 1.25, eo(clamp(lt / 0.35, 0, 1)));
      K.pill("38 MİKROSANİYE", 540, 320, 48, C.yellow, C.ink, 1.05);
    }
  });
  cue(cut(4) + 0.04, 'slam');

  add({
    name: 'S06', t0: cut(5),
    draw(t, lt) {
      backdrop(t, true);
      const s = eo(clamp(lt / 0.45, 0, 1));
      ell(540, 630, 220 * s, 130 * s, Math.sin(lt * 3) * 0.15, "#38BDF8");
      K.pill("GÜNDE 11 KM SAPMA", 540, 930, 46, C.cyan, C.ink, 1.0);
    }
  });
  cue(cut(5) + 0.05, 'slide');

  add({
    name: 'S07', t0: cut(6),
    draw(t, lt) {
      backdrop(t, false);
      K.man({ x: 540, y: 760, s: 1.0, arm: K.ARM.up, eyes: 'wide', mouth: 'open', brow: 'up' });
      K.pill("OTOMATİK DÜZELTME", 540, 310, 46, "#38BDF8", C.ink, 1.05);
    }
  });
  cue(cut(6) + 0.05, 'pop');

  add({
    name: 'S08', t0: cut(7),
    draw(t, lt) {
      backdrop(t, true);
      const s = eo(clamp(lt / 0.4, 0, 1));
      bigText("GÜNDE 11 KM HATA!", 540, 560, 72, C.yellow, 0, 0.9 + s * 0.12);
      K.pill("CEBİNDEKİ FİZİK", 540, 880, 44, C.white, C.ink, 1.0);
    }
  });
  cue(cut(7) + 0.05, 'whoosh');

  return { shots: S, cues: CUES };
}
