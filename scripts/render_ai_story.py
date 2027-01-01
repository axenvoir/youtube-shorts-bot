#!/usr/bin/env python3
"""2D Cel-Shaded Studio Simulation Engine (v4) — 1080x1920 @ 30fps.
Upgrades over v3.1:
- 3-tone cel-shading helpers (base + shadow clip + specular rim + #1E1B18 ink)
- Contact ground shadows, squash-and-stretch physics, idle breathing, blinking expressive eyes
- Animated dial gauges, thought bubbles, bubbles/particles, liquid waves, camera impact shake
- Multi-layer procedural SFX (bubble-pop + zoom-whoosh + finale chime)
"""
from __future__ import annotations
import base64, http.client, json, os, re, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import urlparse

USER_AGENT = "youtube-shorts-bot/4.0"
GEMINI_MODELS = ["gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-2.5-flash-lite"]

SIM_KIT_JS = r"""
const KIT = {
  _ctx: null,
  _isCtx(x) { return !!(x && typeof x.save === 'function' && typeof x.beginPath === 'function'); },
  clamp(v, a, b) { return Math.max(a, Math.min(b, v)); },
  lerp(a, b, t) { return a + (b - a) * this.clamp(t, 0, 1); },
  easeOutCubic(t) { t = this.clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); },
  easeInOutCubic(t) { t = this.clamp(t, 0, 1); return t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2; },
  easeOutBack(t) { t = this.clamp(t, 0, 1); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3*Math.pow(t-1,3) + c1*Math.pow(t-1,2); },
  springPop(t) {
    t = this.clamp(t, 0, 1);
    if (t === 0 || t === 1) return t;
    return 1 - Math.pow(2, -10 * t) * Math.cos((t * 10 - 0.75) * (2 * Math.PI) / 3);
  },
  squashPop(t) {
    const p = this.springPop(t);
    const d = (p - 1) * 0.35;
    return { sx: Math.max(0.01, p + d), sy: Math.max(0.01, p - d) };
  },
  breathe(t, speed = 2.6, amp = 0.03) {
    const s = Math.sin(t * speed) * amp;
    return { sx: 1 + s, sy: 1 - s };
  },
  blink(t, offset = 0) {
    const c = (t + offset) % 3.6;
    return (c > 3.44 && c < 3.56) ? 0.12 : 1.0;
  },
  shake(t, impactT, amp = 10, dur = 0.45) {
    const dt = t - impactT;
    if (dt < 0 || dt > dur) return { x: 0, y: 0 };
    const k = (1 - dt / dur) * amp;
    return { x: Math.sin(dt * 65) * k, y: Math.cos(dt * 53) * k * 0.7 };
  },
  phase(t, start, dur) { return this.clamp((t - start) / Math.max(0.001, dur), 0, 1); },
  ink(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [lw = 4.5, color = '#1E1B18'] = args;
    ctx.strokeStyle = color; ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  },
  groundShadow(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, rx = 60, ry = 16, alpha = 0.22] = args;
    ctx.save(); ctx.fillStyle = `rgba(20,18,16,${alpha})`;
    ctx.beginPath(); ctx.ellipse(x, y, Math.max(1, rx), Math.max(1, ry), 0, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  },
  roundRect(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    let [x, y, w, h, r = 12, fill = null, lw = 4.5, stroke = '#1E1B18'] = args;
    r = Math.max(0, Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2));
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (lw > 0) { this.ink(ctx, lw, stroke); ctx.stroke(); }
  },
  celBox(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, w, h, r = 16, fill = '#E2E8F0', lw = 4.5] = args;
    ctx.save();
    this.roundRect(ctx, x, y, w, h, r, fill, 0);
    ctx.clip();
    // Bottom-right cel shadow band
    ctx.fillStyle = 'rgba(15,15,20,0.14)';
    ctx.fillRect(x, y + h * 0.76, w, h * 0.26);
    ctx.fillRect(x + w * 0.84, y, w * 0.18, h);
    // Top-left specular highlight band
    ctx.fillStyle = 'rgba(255,255,255,0.28)';
    ctx.fillRect(x + 6, y + 6, w - 12, Math.max(8, h * 0.14));
    ctx.restore();
    this.roundRect(ctx, x, y, w, h, r, null, lw, '#1E1B18');
  },
  circle(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, r, fill = null, lw = 4.5, stroke = '#1E1B18'] = args;
    ctx.beginPath(); ctx.arc(x, y, Math.max(0.5, r), 0, Math.PI * 2);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (lw > 0) { this.ink(ctx, lw, stroke); ctx.stroke(); }
  },
  celCircle(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, r, fill = '#FFD166', lw = 4.5] = args;
    if (r <= 0.5) return;
    ctx.save();
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fillStyle = fill; ctx.fill(); ctx.clip();
    ctx.beginPath(); ctx.arc(x + r*0.24, y + r*0.24, r, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(15,15,20,0.16)'; ctx.fill();
    ctx.beginPath(); ctx.ellipse(x - r*0.32, y - r*0.34, r*0.28, r*0.16, -0.6, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,255,255,0.38)'; ctx.fill();
    ctx.restore();
    this.circle(ctx, x, y, r, null, lw, '#1E1B18');
  },
  drawCuteEyes(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, spacing = 22, r = 7, t = 0, mood = 'normal', offset = 0] = args;
    const b = this.blink(t, offset);
    for (const s of [-1, 1]) {
      const ex = x + s * spacing * 0.5;
      ctx.save(); ctx.translate(ex, y); ctx.scale(1, b);
      if (mood === 'happy') {
        ctx.beginPath(); ctx.arc(0, 2, r, Math.PI, 0); this.ink(ctx, 4, '#1E1B18'); ctx.stroke();
      } else {
        this.circle(ctx, 0, 0, mood === 'shocked' ? r * 1.25 : r, '#1E1B18', 0);
        this.circle(ctx, -r*0.28, -r*0.28, r*0.34, '#FFFFFF', 0);
      }
      ctx.restore();
      if (mood === 'worried') {
        ctx.beginPath(); ctx.moveTo(ex - r, y - r*1.7 + (s < 0 ? 4 : -2));
        ctx.lineTo(ex + r, y - r*1.7 + (s < 0 ? -2 : 4)); this.ink(ctx, 3.5, '#1E1B18'); ctx.stroke();
      }
    }
  },
  drawThoughtBubble(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, r = 95, pop = 1, drawInside = null] = args;
    if (pop <= 0.01) return;
    ctx.save(); ctx.translate(x, y); ctx.scale(pop, pop);
    this.circle(ctx, -r*0.45, r*1.12, 12, '#FFFFFF', 4);
    this.circle(ctx, -r*0.22, r*0.86, 20, '#FFFFFF', 4);
    this.circle(ctx, 4, 6, r, 'rgba(0,0,0,0.18)', 0);
    this.circle(ctx, 0, 0, r, '#FFFDF7', 5);
    if (typeof drawInside === 'function') drawInside(ctx);
    ctx.restore();
  },
  drawGauge(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, r = 68, val = 0.5, label = '', pop = 1] = args;
    if (pop <= 0.01) return;
    ctx.save(); ctx.translate(x, y); ctx.scale(pop, pop);
    this.circle(ctx, 4, 6, r, 'rgba(0,0,0,0.2)', 0);
    this.circle(ctx, 0, 0, r, '#FFFDF7', 5);
    // Colored arcs
    const arcs = [['#38BDF8', Math.PI, Math.PI*1.35], ['#43C655', Math.PI*1.35, Math.PI*1.68], ['#EF4444', Math.PI*1.68, Math.PI*2]];
    for (const [col, a0, a1] of arcs) {
      ctx.beginPath(); ctx.arc(0, 0, r*0.74, a0, a1); this.ink(ctx, 14, col); ctx.stroke();
    }
    const ang = Math.PI + this.clamp(val, 0, 1) * Math.PI;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ang)*r*0.65, Math.sin(ang)*r*0.65);
    this.ink(ctx, 6, '#1E1B18'); ctx.stroke();
    this.circle(ctx, 0, 0, 9, '#1E1B18', 0);
    if (label) {
      ctx.font = '900 24px "DejaVu Sans", Arial, sans-serif'; ctx.fillStyle = '#1E1B18';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(label), 0, r*0.42);
    }
    ctx.restore();
  },
  drawBubbles(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, w = 200, h = 400, t = 0, count = 10, color = 'rgba(255,255,255,0.45)'] = args;
    ctx.save();
    for (let i = 0; i < count; i++) {
      const p = (t * (0.28 + (i % 3) * 0.09) + i / count) % 1;
      const bx = x + ((i * 73) % Math.max(1, w)) + Math.sin(t * 3 + i) * 14;
      const by = y + h - p * h;
      const br = 8 + (i % 4) * 5;
      this.circle(ctx, bx, by, br, color, 2.5, 'rgba(30,27,24,0.35)');
    }
    ctx.restore();
  },
  drawBadge(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, text, bg = '#FF8C42', textColor = '#FFFFFF', pop = 1, fontSize = 42] = args;
    if (pop <= 0.01) return;
    const sp = this.squashPop(pop);
    ctx.save(); ctx.translate(x, y); ctx.scale(sp.sx, sp.sy);
    ctx.font = `900 ${fontSize}px "DejaVu Sans", Arial, sans-serif`;
    const s = String(text ?? '');
    const bw = ctx.measureText(s).width + 56, bh = fontSize + 28;
    this.roundRect(ctx, -bw/2 + 4, -bh/2 + 6, bw, bh, bh/2, 'rgba(0,0,0,0.22)', 0);
    this.roundRect(ctx, -bw/2, -bh/2, bw, bh, bh/2, bg, 4.5, '#1E1B18');
    ctx.fillStyle = textColor; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 5; ctx.strokeStyle = '#1E1B18'; ctx.strokeText(s, 0, 2); ctx.fillText(s, 0, 2);
    ctx.restore();
  },
  drawConceptTitle(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, text, color = '#4AD66D', pop = 1] = args;
    if (pop <= 0.01) return;
    const sp = this.squashPop(pop);
    ctx.save(); ctx.translate(x, y); ctx.scale(sp.sx, sp.sy);
    ctx.font = '900 58px "DejaVu Sans", Arial, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 11; ctx.lineJoin = 'round'; ctx.strokeStyle = '#1E1B18';
    const s = String(text ?? '');
    ctx.strokeText(s, 0, 0); ctx.fillStyle = color; ctx.fillText(s, 0, 0);
    ctx.restore();
  },
  drawCheck(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, pop = 1, r = 34] = args;
    if (pop <= 0.01) return;
    const sp = this.squashPop(pop);
    ctx.save(); ctx.translate(x, y); ctx.scale(sp.sx, sp.sy);
    this.circle(ctx, 3, 5, r, 'rgba(0,0,0,0.22)', 0);
    this.celCircle(ctx, 0, 0, r, '#43C655', 4.5);
    ctx.beginPath(); ctx.moveTo(-r*0.42, 0); ctx.lineTo(-r*0.1, r*0.34); ctx.lineTo(r*0.45, -r*0.34);
    this.ink(ctx, 8, '#FFFFFF'); ctx.stroke(); ctx.restore();
  },
  drawCross(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, pop = 1, r = 34] = args;
    if (pop <= 0.01) return;
    const sp = this.squashPop(pop);
    ctx.save(); ctx.translate(x, y); ctx.scale(sp.sx, sp.sy);
    this.celCircle(ctx, 0, 0, r, '#E63946', 4.5);
    ctx.beginPath(); ctx.moveTo(-r*0.35, -r*0.35); ctx.lineTo(r*0.35, r*0.35);
    ctx.moveTo(r*0.35, -r*0.35); ctx.lineTo(-r*0.35, r*0.35);
    this.ink(ctx, 8, '#FFFFFF'); ctx.stroke(); ctx.restore();
  },
  drawArrow(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x1, y1, x2, y2, color = '#FFD54F', doubleHead = false, lw = 10] = args;
    const ang = Math.atan2(y2 - y1, x2 - x1), hl = 26;
    ctx.save();
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); this.ink(ctx, lw + 7, '#1E1B18'); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); this.ink(ctx, lw, color); ctx.stroke();
    const head = (px, py, a) => {
      ctx.beginPath(); ctx.moveTo(px, py);
      ctx.lineTo(px - hl*Math.cos(a - 0.55), py - hl*Math.sin(a - 0.55));
      ctx.lineTo(px - hl*Math.cos(a + 0.55), py - hl*Math.sin(a + 0.55)); ctx.closePath();
      ctx.fillStyle = color; ctx.fill(); this.ink(ctx, 4, '#1E1B18'); ctx.stroke();
    };
    head(x2, y2, ang); if (doubleHead) head(x1, y1, ang + Math.PI);
    ctx.restore();
  },
  drawTimeSkip(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [label = '', alpha = 1] = args;
    if (alpha <= 0.01) return;
    ctx.save(); ctx.globalAlpha = this.clamp(Number(alpha) || 1, 0, 1);
    const x = 68, y = 175;
    for (let i = 0; i < 2; i++) {
      const tx = x + i * 26;
      ctx.beginPath(); ctx.moveTo(tx, y - 16); ctx.lineTo(tx + 24, y); ctx.lineTo(tx, y + 16); ctx.closePath();
      ctx.fillStyle = '#FFD54F'; ctx.fill(); this.ink(ctx, 3.5, '#1E1B18'); ctx.stroke();
    }
    ctx.font = '800 40px "DejaVu Sans", Arial, sans-serif';
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.lineWidth = 8; ctx.lineJoin = 'round';
    const s = String(label ?? '');
    ctx.strokeStyle = '#1E1B18'; ctx.strokeText(s, x + 62, y + 1);
    ctx.fillStyle = '#FFFFFF'; ctx.fillText(s, x + 62, y + 1);
    ctx.restore();
  },
  drawSmoke(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, t = 0, count = 5] = args;
    ctx.save();
    for (let i = 0; i < count; i++) {
      const p = (t * 0.7 + i / count) % 1;
      ctx.globalAlpha = (1 - p) * 0.55;
      this.circle(ctx, x + Math.sin(p*6+i)*22, y - p*160, 16 + p*34, '#B0B8C1', 0);
    }
    ctx.restore();
  },
  drawShiver(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, r = 30, t = 0] = args;
    ctx.save(); const wob = Math.sin(t * 42) * 4; this.ink(ctx, 4, '#1E1B18');
    for (const s of [-1, 1]) {
      ctx.beginPath(); ctx.arc(x + s*(r+12) + wob, y, 16, s < 0 ? 2.2 : -0.9, s < 0 ? 4.1 : 0.9); ctx.stroke();
    }
    ctx.restore();
  },
  drawZone(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [x, y, w, h, color = '#FF8C42', alpha = 0.28] = args;
    ctx.save(); ctx.globalAlpha = alpha; ctx.fillStyle = color; ctx.fillRect(x, y, w, h); ctx.restore();
  },
  drawVignette(ctx) {
    ctx.save();
    const g = ctx.createRadialGradient(540, 960, 420, 540, 960, 1180);
    g.addColorStop(0, 'rgba(0,0,0,0)');
    g.addColorStop(1, 'rgba(15,12,10,0.22)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 1920);
    ctx.restore();
  },
  withCamera(...args) {
    const ctx = this._isCtx(args[0]) ? args.shift() : this._ctx;
    const [zoom = 1, cx = 540, cy = 960, drawFn] = args;
    if (typeof drawFn !== 'function') return;
    ctx.save(); ctx.translate(540, 960); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy); drawFn(); ctx.restore();
  },
  drawSubtitles(ctx, groups, t) {
    let active = null;
    for (const g of groups) { if (t >= g.start && t <= g.end) { active = g; break; } }
    if (!active) return;
    ctx.save();
    ctx.font = '900 58px "DejaVu Sans", Arial, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = 12; ctx.strokeStyle = '#0D0D0D';
    ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 4;
    ctx.strokeText(active.text, 540, 1480); ctx.shadowBlur = 0;
    ctx.fillStyle = '#FFFFFF'; ctx.fillText(active.text, 540, 1480);
    ctx.restore();
  }
};
"""

class SimpleCDP:
    def __init__(self, ws_url: str):
        parsed = urlparse(ws_url)
        host, port = parsed.hostname or "127.0.0.1", parsed.port or 9222
        path = parsed.path or "/"
        self.sock = socket.create_connection((host, port), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        self.sock.sendall(f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf: buf += self.sock.recv(4096)
        if b"101" not in buf.split(b"\r\n", 1)[0]: raise RuntimeError("WS handshake failed")
        self._id, self._buf = 0, buf.split(b"\r\n\r\n", 1)[1]
    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            c = self.sock.recv(65536)
            if not c: raise RuntimeError("WS closed")
            self._buf += c
        out, self._buf = self._buf[:n], self._buf[n:]
        return out
    def _read_msg(self) -> dict:
        while True:
            b1, b2 = self._recv_exact(2)
            op, ln = b1 & 0x0F, b2 & 0x7F
            if ln == 126: ln = struct.unpack("!H", self._recv_exact(2))[0]
            elif ln == 127: ln = struct.unpack("!Q", self._recv_exact(8))[0]
            pl = self._recv_exact(ln)
            if op == 1: return json.loads(pl.decode("utf-8"))
            if op == 8: raise RuntimeError("WS closed")
    def _send_text(self, text: str) -> None:
        data, mask = text.encode("utf-8"), os.urandom(4)
        hdr = bytearray([0x81])
        n = len(data)
        if n < 126: hdr.append(0x80 | n)
        elif n < 65536: hdr.append(0x80 | 126); hdr.extend(struct.pack("!H", n))
        else: hdr.append(0x80 | 127); hdr.extend(struct.pack("!Q", n))
        hdr.extend(mask)
        self.sock.sendall(bytes(hdr) + bytes(b ^ mask[i & 3] for i, b in enumerate(data)))
    def call(self, method: str, params: dict | None = None) -> dict:
        self._id += 1; cid = self._id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = self._read_msg()
            if msg.get("id") == cid:
                if "error" in msg: raise RuntimeError(f"CDP {method}: {msg['error']}")
                return msg.get("result", {})
    def close(self) -> None:
        try: self.sock.close()
        except Exception: pass

def find_chrome() -> str:
    for c in ("google-chrome", "chromium", "chromium-browser", "/usr/bin/google-chrome", "/usr/bin/chromium"):
        r = subprocess.run(["which", c], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip(): return r.stdout.strip()
    raise RuntimeError("Chrome not found")

def build_subtitle_groups(words_data: list[dict], dur: float) -> list[dict]:
    valid = [{"word": str(w.get("word", "")).strip(), "start": float(w.get("start", 0.0)), "end": float(w.get("end", 0.0))} for w in words_data if str(w.get("word", "")).strip()]
    groups, cur, chars = [], [], 0
    for w in valid:
        wl = len(w["word"])
        gap = (w["start"] - cur[-1]["end"]) if cur else 0.0
        if cur and (len(cur) >= 3 or chars + 1 + wl > 18 or gap > 0.45):
            groups.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": " ".join(x["word"] for x in cur)})
            cur, chars = [w], wl
        else:
            cur.append(w); chars = wl if len(cur) == 1 else chars + 1 + wl
    if cur:
        groups.append({"start": cur[0]["start"], "end": min(dur, cur[-1]["end"] + 0.15), "text": " ".join(x["word"] for x in cur)})
    return groups

def generate_scene_js_via_gemini(script: dict, lines_data: dict) -> str | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key: return None
    lines_meta = lines_data.get("lines", [])
    title = str(script.get("title", "")).strip()
    numbered = "\n".join(f"Line {i} ({lm['start']:.2f}s-{lm['end']:.2f}s): {script['lines'][i].get('text', '')}" for i, lm in enumerate(lines_meta) if i < len(script.get("lines", [])))
    prompt = (
        f"You are a Lead 2D Cel-Shaded Animation Director (studio-quality cozy black-outlined 2D explainer Shorts like Kurzgesagt / viral 2D simulation channels).\n"
        f"Write ONLY a richly detailed JavaScript function `function renderScene(ctx, t, dur, lines, kit) {{ ... }}` for a 1080x1920 vertical 30fps canvas.\n\n"
        f"Episode Title: {title}\nDuration: {lines_data['duration']:.2f}s\nTurkish Narration Beats:\n{numbered}\n\n"
        f"STUDIO `kit` HELPERS (all auto-bind ctx, smooth & anti-aliased):\n"
        f"- Motion: kit.clamp, kit.lerp, kit.easeOutCubic, kit.easeInOutCubic, kit.easeOutBack, kit.springPop, kit.squashPop(t)->{{sx,sy}}, kit.breathe(t, speed, amp)->{{sx,sy}}, kit.blink(t, offset), kit.shake(t, impactT, amp, dur)->{{x,y}}, kit.phase(t, start, dur)\n"
        f"- Cel-shaded shapes: kit.celBox(ctx, x, y, w, h, r, fill, lw), kit.celCircle(ctx, x, y, r, fill, lw), kit.roundRect, kit.circle, kit.groundShadow(ctx, x, y, rx, ry, alpha), kit.ink(ctx, lw, color)\n"
        f"- Expressive & UI: kit.drawCuteEyes(ctx, x, y, spacing, r, t, mood, offset) [mood:'normal'|'happy'|'shocked'|'worried'], kit.drawThoughtBubble(ctx, x, y, r, pop, (ctx)=>{{...}}), kit.drawGauge(ctx, x, y, r, val0to1, label, pop), kit.drawBubbles(ctx, x, y, w, h, t, count, color)\n"
        f"- Explainer graphics: kit.drawBadge(ctx, x, y, text, bg, textColor, pop, fontSize), kit.drawConceptTitle(ctx, x, y, text, color, pop), kit.drawCheck(ctx, x, y, pop, r), kit.drawCross(ctx, x, y, pop, r), kit.drawArrow(ctx, x1, y1, x2, y2, color, doubleHead, lw), kit.drawTimeSkip(ctx, label, alpha), kit.drawSmoke(ctx, x, y, t, count), kit.drawShiver(ctx, x, y, r, t), kit.drawZone(ctx, x, y, w, h, color, alpha)\n"
        f"- Camera: kit.withCamera(ctx, zoom, cx, cy, () => {{ ... }})\n\n"
        f"MANDATORY STUDIO ANIMATION STANDARDS (MAKE THIS LOOK HAND-ANIMATED!):\n"
        f"1. **3-Tone Cel Shading & Depth:** Use `kit.celBox`, `kit.celCircle`, custom curved Bezier paths with inner shadow + top highlight + crisp 4.5px `#1E1B18` outlines, and `kit.groundShadow` under every grounded object so nothing floats.\n"
        f"2. **Rich 4-Layer Vertical Composition:** Fill ALL of 1080x1920 cleanly: Layer 1 (y=0..600) atmospheric sky/environment/clouds/light-shafts/stars with slow parallax drift; Layer 2 (y=500..1350) articulated multi-part hero subject/creature/machine with moving limbs/gears/organs/particles; Layer 3 (y=1250..1920) detailed ground/water/cross-section cutaway; keep y=1420..1550 clean for white subtitles.\n"
        f"3. **Constant Living Secondary Motion (ZERO Static Frames!):** Every character/subject must have `kit.breathe(t)` idle motion, blinking `kit.drawCuteEyes` (if living) or spinning/pulsing mechanical parts (if machine/space), floating ambient particles/bubbles/sparks, and smooth `kit.squashPop` entrances!\n"
        f"4. **Beat-by-Beat Visual Storytelling + Camera Choreography:** Sync EVERY Turkish line `lines[i].start`..`lines[i].end` with a dramatic camera zoom/pan (`kit.withCamera` + `kit.shake` on shocking beats), cutaway X-ray reveal, animated dial `kit.drawGauge` or `kit.drawThoughtBubble`, crisp Turkish `kit.drawBadge` / `kit.drawConceptTitle`, yellow `kit.drawArrow`, and green `kit.drawCheck`!\n"
        f"5. NEVER draw subtitles yourself. Pure vanilla Canvas2D JS, NO external files, NO async, NO syntax errors. Aim for rich, detailed craft (8000-13000 chars). Return ONLY code inside ```javascript ... ```."
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.55}}).encode("utf-8")
    models = [m for m in [os.environ.get("GEMINI_MODEL", "").strip(), *GEMINI_MODELS] if m]
    for model in dict.fromkeys(models):
        try:
            conn = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=90)
            conn.request("POST", f"/v1beta/models/{model}:generateContent?key={api_key}", body=body, headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
            resp = conn.getresponse()
            data = resp.read().decode("utf-8", errors="replace")
            conn.close()
            if resp.status != 200:
                print(f"[render_2d_sim] Gemini {model} HTTP {resp.status}, trying next...", file=sys.stderr, flush=True)
                continue
            res = json.loads(data)
            raw = "".join(p.get("text", "") for p in res.get("candidates", [{}])[0].get("content", {}).get("parts", [])).strip()
            m = re.search(r"```(?:javascript|js)?\s*(.*?)```", raw, re.S)
            code = m.group(1).strip() if m else raw
            if "function renderScene" in code:
                print(f"[render_2d_sim] Gemini ({model}) generated v4 studio 2D animation ({len(code)} chars).", flush=True)
                return code
        except Exception as exc:
            print(f"[render_2d_sim] Gemini {model} failed ({exc}), trying next...", file=sys.stderr, flush=True)
    return None

def validate_js_syntax(js_code: str) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
        tf.write(SIM_KIT_JS + "\n" + js_code + "\n")
        p = tf.name
    try:
        res = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[render_2d_sim] JS syntax error: {res.stderr[:250]}", file=sys.stderr, flush=True)
            return False
        return True
    finally:
        Path(p).unlink(missing_ok=True)

def synthesize_studio_sfx(base_audio: Path, lines_meta: list[dict], total_dur: float, out_audio: Path) -> Path:
    """Layer 3 distinct procedural explainer SFX: bubble-pop, subtle zoom-whoosh, and finale chime."""
    beats = [float(lm["start"]) for lm in lines_meta[1:] if 0.5 < float(lm["start"]) < total_dur - 0.5][:10]
    if not beats: return base_audio
    wd = out_audio.parent
    pop = wd / "_pop.wav"
    whoosh = wd / "_whoosh.wav"
    chime = wd / "_chime.wav"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=580:duration=0.08", "-af", "asetrate=48000*1.15,aresample=48000,afade=t=in:st=0:d=0.01,afade=t=out:st=0.025:d=0.045,volume=0.15", "-ar", "48000", "-ac", "2", str(pop)], check=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "anoisesrc=color=pink:duration=0.22:amplitude=0.12", "-af", "bandpass=f=700:w=450,afade=t=in:st=0:d=0.06,afade=t=out:st=0.10:d=0.12,volume=0.25", "-ar", "48000", "-ac", "2", str(whoosh)], check=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=784:duration=0.22", "-af", "afade=t=in:st=0:d=0.01,afade=t=out:st=0.05:d=0.17,volume=0.14", "-ar", "48000", "-ac", "2", str(chime)], check=True)

    inputs = ["-i", str(base_audio)]
    f_parts, labels = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo[base]"], ["[base]"]
    for i, bt in enumerate(beats):
        sfx_file = chime if i == len(beats) - 1 else (whoosh if i % 2 == 1 else pop)
        inputs.extend(["-i", str(sfx_file)])
        ms = max(0, int((bt - (0.06 if sfx_file == whoosh else 0.0)) * 1000))
        f_parts.append(f"[{i+1}:a]adelay={ms}|{ms}[s{i}]"); labels.append(f"[s{i}]")
    f_parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95[aout]")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(f_parts), "-map", "[aout]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(out_audio)], check=True)
    return out_audio

def render_2d_sim(project_dir: Path, out_mp4: Path) -> None:
    script = json.loads((project_dir / "script.json").read_text(encoding="utf-8"))
    lines_data = json.loads((project_dir / "data" / "lines.json").read_text(encoding="utf-8"))
    words_data = json.loads((project_dir / "data" / "words.json").read_text(encoding="utf-8"))
    mix_wav = project_dir / "data" / "mix.wav"
    if not mix_wav.exists(): mix_wav = project_dir / "data" / "narration.wav"
    total_dur = float(lines_data["duration"])
    lines_meta = lines_data["lines"]
    sub_groups = build_subtitle_groups(words_data, total_dur)

    sim_js_file = project_dir / "sim_scene.js"
    scene_js = sim_js_file.read_text(encoding="utf-8") if sim_js_file.is_file() else None
    if not scene_js:
        for _ in range(2):
            cand = generate_scene_js_via_gemini(script, lines_data)
            if cand and validate_js_syntax(cand):
                scene_js = cand; break
    if not scene_js:
        raise RuntimeError("Gemini did not produce valid 2D simulation JS")

    work_dir = project_dir / "sim_2d_build"
    work_dir.mkdir(parents=True, exist_ok=True)
    html_path = work_dir / "stage.html"
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;overflow:hidden;background:#000;}}canvas{{display:block;width:1080px;height:1920px;}}</style></head><body><canvas id="c" width="1080" height="1920"></canvas><script>
const LINES = {json.dumps(lines_meta)};
const SUBS = {json.dumps(sub_groups, ensure_ascii=False)};
const DUR = {total_dur:.4f};
{SIM_KIT_JS}
{scene_js}
const ctx = document.getElementById('c').getContext('2d');
ctx.imageSmoothingEnabled = true;
ctx.imageSmoothingQuality = 'high';
KIT._ctx = ctx;
window.renderAt = function(t) {{
  KIT._ctx = ctx;
  ctx.clearRect(0, 0, 1080, 1920);
  renderScene(ctx, t, DUR, LINES, KIT);
  KIT.drawVignette(ctx);
  KIT.drawSubtitles(ctx, SUBS, t);
  return true;
}};
window.renderAt(0);
</script></body></html>"""
    html_path.write_text(html, encoding="utf-8")

    try: final_audio = synthesize_studio_sfx(mix_wav, lines_meta, total_dur, work_dir / "mix_sfx.wav")
    except Exception: final_audio = mix_wav

    chrome_bin = find_chrome()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    udir = work_dir / "chrome_profile"; udir.mkdir(exist_ok=True)
    proc = subprocess.Popen([chrome_bin, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--hide-scrollbars", f"--remote-debugging-port={port}", f"--user-data-dir={udir}", "--window-size=1080,1920", html_path.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cdp = None
    try:
        ws_url = None
        for _ in range(40):
            try:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                c.request("GET", "/json")
                tabs = json.loads(c.getresponse().read().decode("utf-8"))
                c.close()
                for tab in tabs:
                    if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                        ws_url = tab["webSocketDebuggerUrl"]; break
                if ws_url: break
            except Exception: time.sleep(0.25)
        if not ws_url: raise RuntimeError("Could not connect to Chrome CDP")
        cdp = SimpleCDP(ws_url)
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1080, "height": 1920, "deviceScaleFactor": 1, "mobile": False})
        time.sleep(0.3)
        for test_t in (0.0, total_dur * 0.5, max(0.0, total_dur - 0.2)):
            chk = cdp.call("Runtime.evaluate", {"expression": f"window.renderAt({test_t:.3f})", "returnByValue": True})
            if chk.get("exceptionDetails"): raise RuntimeError(f"Canvas runtime error at t={test_t}: {chk['exceptionDetails']}")

        fps = 30
        total_frames = max(30, int(round((total_dur + 0.15) * fps)))
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        ff = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-", "-i", str(final_audio), "-map", "0:v", "-map", "1:a", "-t", f"{total_dur+0.15:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out_mp4)], stdin=subprocess.PIPE)
        for f_idx in range(total_frames):
            t_sec = f_idx / fps
            cdp.call("Runtime.evaluate", {"expression": f"window.renderAt({t_sec:.4f})"})
            shot = cdp.call("Page.captureScreenshot", {"format": "jpeg", "quality": 94})
            ff.stdin.write(base64.b64decode(shot["data"]))
        ff.stdin.close()
        if ff.wait() != 0: raise RuntimeError("FFmpeg encode failed")
        print(f"RENDER_OK {out_mp4} ({out_mp4.stat().st_size//1024} KB, {total_frames} frames @ 30fps, 2D Cel-Shaded Studio v4)", flush=True)
    finally:
        if cdp: cdp.close()
        proc.terminate()
        try: proc.wait(timeout=5)
        except Exception: proc.kill()

def main() -> int:
    if len(sys.argv) != 3: return 2
    render_2d_sim(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
