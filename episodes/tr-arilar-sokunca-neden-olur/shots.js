import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  const backdrop = (t, xrayMode, hasBg) => {
    if (hasBg) return;
    if (xrayMode) {
      K.xray(t);
    } else {
      ctx.fillStyle = "#0B242A";
      ctx.fillRect(0, 0, W, H);
    }
  };

  // S01: Hook
  add({
    id: 'S01', at: cut(0),
    draw(lt, d, t, hasBg) {
      backdrop(t, false, hasBg);
      K.shockLines(540, 620, 260 + Math.sin(lt * 8) * 18, 0.55);
      circle(540, 620, 140 + eo(clamp(lt / 0.4, 0, 1)) * 30, "#22D3EE");
      bigText("ARILAR NEDEN ÖLÜR?", 540, 360, 72, C.white, -0.02, 0.9 + eo(clamp(lt / 0.35, 0, 1)) * 0.12);
      K.pill("ÇENTİKLİ İĞNE", 540, 920, 44, "#22D3EE", C.ink, 1.0);
    }
  });
  cue(cut(0) + 0.05, 'slam');

  // S02: Mechanism 1
  add({
    id: 'S02', at: cut(1),
    draw(lt, d, t, hasBg) {
      backdrop(t, true, hasBg);
      const s = eo(clamp(lt / 0.4, 0, 1));
      K.man({ x: 540, y: 760, s: 0.95, arm: K.ARM.point, eyes: 'wide', mouth: 'o', brow: 'up' });
      K.pill("BÖCEKTE ÇIKAR", 540, 320, 48, C.cyan, C.ink, 0.85 + s * 0.15);
    }
  });
  cue(cut(1) + 0.05, 'whoosh');

  // S03: Escalation
  add({
    id: 'S03', at: cut(2),
    draw(lt, d, t, hasBg) {
      backdrop(t, false, hasBg);
      const pProg = eo(clamp(lt / 0.6, 0, 1));
      K.stopwatch(540, 600, 1.35, pProg * Math.PI * 1.4);
      K.pill("İNSAN DERİSİ KALIN", 540, 940, 46, C.yellow, C.ink, 1.0);
    }
  });
  cue(cut(2) + 0.06, 'tock');

  // S04: Deep Dive
  add({
    id: 'S04', at: cut(3),
    draw(lt, d, t, hasBg) {
      backdrop(t, true, hasBg);
      const pulse = 1 + Math.sin(lt * 10) * 0.08;
      circle(540, 620, 165 * pulse, C.red);
      circle(540, 620, 105 * pulse, C.yellow);
      K.pill("İĞNE TAKILIR", 540, 340, 48, C.red, C.white, 1.0);
    }
  });
  cue(cut(3) + 0.05, 'pop');

  // S05: Mid-video Twist
  add({
    id: 'S05', at: cut(4),
    draw(lt, d, t, hasBg) {
      backdrop(t, false, hasBg);
      K.shockLines(540, 600, 300, 0.7);
      K.redX(540, 600, 1.25, eo(clamp(lt / 0.35, 0, 1)));
      K.pill("ZEHİR POMPASI", 540, 320, 50, C.yellow, C.ink, 1.05);
    }
  });
  cue(cut(4) + 0.04, 'slam');

  // S06: Consequence
  add({
    id: 'S06', at: cut(5),
    draw(lt, d, t, hasBg) {
      backdrop(t, true, hasBg);
      const s = eo(clamp(lt / 0.45, 0, 1));
      ell(540, 630, 220 * s, 130 * s, Math.sin(lt * 3) * 0.15, "#22D3EE");
      K.pill("YABAN ARISI FARKLI", 540, 930, 46, C.cyan, C.ink, 1.0);
    }
  });
  cue(cut(5) + 0.05, 'slide');

  // S07: Climax
  add({
    id: 'S07', at: cut(6),
    draw(lt, d, t, hasBg) {
      backdrop(t, false, hasBg);
      K.man({ x: 540, y: 760, s: 1.0, arm: K.ARM.up, eyes: 'wide', mouth: 'open', brow: 'up' });
      K.pill("KOVAN SAVUNMASI", 540, 310, 48, "#22D3EE", C.ink, 1.05);
    }
  });
  cue(cut(6) + 0.05, 'pop');

  // S08: Loop Ending
  add({
    id: 'S08', at: cut(7),
    draw(lt, d, t, hasBg) {
      backdrop(t, true, hasBg);
      const s = eo(clamp(lt / 0.4, 0, 1));
      bigText("DOĞANIN TASARIMI", 540, 560, 74, C.yellow, 0, 0.9 + s * 0.12);
      K.pill("DOĞAL DENGE", 540, 880, 44, C.white, C.ink, 1.0);
    }
  });
  cue(cut(7) + 0.05, 'whoosh');

  return { shots: S, cues: CUES };
}
