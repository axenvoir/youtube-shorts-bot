#!/usr/bin/env python3
"""v5: 2D Cel-Shaded Illustrated Animation + Live Motion-Graphics Engine (1080x1920 @ 30fps).
Combines real 2D black-outlined cel-shaded cartoon illustrations (Cloudflare Flux, $0)
with live 30fps Canvas2D motion graphics (particles, smoke, sparks, heat/cold zones,
animated dial gauges, yellow arrows, popping Turkish badges, green checkmarks, >> time-skip,
eased camera zoom/shake, 8-Civciv clean white outlined subtitles, and 3-layer studio SFX).
"""
from __future__ import annotations
import base64, http.client, json, os, re, socket, struct, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse

USER_AGENT = "youtube-shorts-bot/5.0"
GEMINI_MODELS = ["gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-2.5-flash-lite"]

STYLE_ANCHOR = (
    "clean 2D cel-shaded editorial cartoon illustration, crisp bold dark ink outlines, "
    "cozy vibrant flat pastel colors, soft cel shadows, clean uncluttered composition, "
    "main subject centered cleanly in the middle vertical third for 9:16 vertical framing, "
    "no text, no letters, no numbers, no words, no watermark, no logos"
)

COMPOSITOR_JS = r"""
const K = {
  clamp(v, a, b) { return Math.max(a, Math.min(b, v)); },
  lerp(a, b, t) { return a + (b - a) * this.clamp(t, 0, 1); },
  easeOutCubic(t) { t = this.clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); },
  easeInOutCubic(t) { t = this.clamp(t, 0, 1); return t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2; },
  springPop(t) {
    t = this.clamp(t, 0, 1);
    if (t === 0 || t === 1) return t;
    return 1 - Math.pow(2, -10 * t) * Math.cos((t * 10 - 0.75) * (2 * Math.PI) / 3);
  },
  squashPop(t) {
    const p = this.springPop(t), d = (p - 1) * 0.35;
    return { sx: Math.max(0.01, p + d), sy: Math.max(0.01, p - d) };
  },
  ink(ctx, lw = 4.5, color = '#1E1B18') {
    ctx.strokeStyle = color; ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  },
  roundRect(ctx, x, y, w, h, r, fill, lw = 4.5, stroke = '#1E1B18') {
    r = Math.max(0, Math.min(r, Math.abs(w)/2, Math.abs(h)/2));
    ctx.beginPath(); ctx.moveTo(x+r, y); ctx.arcTo(x+w, y, x+w, y+h, r);
    ctx.arcTo(x+w, y+h, x, y+h, r); ctx.arcTo(x, y+h, x, y, r); ctx.arcTo(x, y, x+w, y, r); ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (lw > 0) { this.ink(ctx, lw, stroke); ctx.stroke(); }
  },
  circle(ctx, x, y, r, fill, lw = 4.5, stroke = '#1E1B18') {
    ctx.beginPath(); ctx.arc(x, y, Math.max(0.5, r), 0, Math.PI*2);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (lw > 0) { this.ink(ctx, lw, stroke); ctx.stroke(); }
  },
  drawBadge(ctx, x, y, text, bg = '#FF8C42', pop = 1) {
    if (!text || pop <= 0.01) return;
    const sp = this.squashPop(pop);
    ctx.save(); ctx.translate(x, y); ctx.scale(sp.sx, sp.sy);
    ctx.font = '900 46px "DejaVu Sans", Arial, sans-serif';
    const s = String(text), bw = ctx.measureText(s).width + 60, bh = 78;
    this.roundRect(ctx, -bw/2+5, -bh/2+7, bw, bh, bh/2, 'rgba(0,0,0,0.28)', 0);
    this.roundRect(ctx, -bw/2, -bh/2, bw, bh, bh/2, bg, 5, '#1E1B18');
    ctx.fillStyle = '#FFFFFF'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 6; ctx.strokeStyle = '#1E1B18'; ctx.strokeText(s, 0, 2); ctx.fillText(s, 0, 2);
    ctx.restore();
  },
  drawCheck(ctx, x, y, pop = 1, isCross = false) {
    if (pop <= 0.01) return;
    const sp = this.squashPop(pop), r = 44;
    ctx.save(); ctx.translate(x, y); ctx.scale(sp.sx, sp.sy);
    this.circle(ctx, 4, 6, r, 'rgba(0,0,0,0.26)', 0);
    this.circle(ctx, 0, 0, r, isCross ? '#E63946' : '#43C655', 5, '#1E1B18');
    ctx.beginPath();
    if (isCross) {
      ctx.moveTo(-16, -16); ctx.lineTo(16, 16); ctx.moveTo(16, -16); ctx.lineTo(-16, 16);
    } else {
      ctx.moveTo(-18, 1); ctx.lineTo(-4, 15); ctx.lineTo(20, -14);
    }
    this.ink(ctx, 9, '#FFFFFF'); ctx.stroke(); ctx.restore();
  },
  drawArrow(ctx, dir, color = '#FFD54F', pop = 1) {
    if (!dir || pop <= 0.01) return;
    const p = this.easeOutCubic(pop);
    let x1=540, y1=560, x2=540, y2=700;
    if (dir === 'up') { x1=540; y1=1140; x2=540; y2=980; }
    else if (dir === 'left') { x1=860; y1=880; x2=700; y2=880; }
    else if (dir === 'right') { x1=220; y1=880; x2=380; y2=880; }
    const cx = this.lerp(x1, x2, p), cy = this.lerp(y1, y2, p);
    const ang = Math.atan2(y2 - y1, x2 - x1), hl = 30;
    ctx.save();
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(cx, cy); this.ink(ctx, 18, '#1E1B18'); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(cx, cy); this.ink(ctx, 11, color); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cx, cy);
    ctx.lineTo(cx - hl*Math.cos(ang - 0.55), cy - hl*Math.sin(ang - 0.55));
    ctx.lineTo(cx - hl*Math.cos(ang + 0.55), cy - hl*Math.sin(ang + 0.55)); ctx.closePath();
    ctx.fillStyle = color; ctx.fill(); this.ink(ctx, 4.5, '#1E1B18'); ctx.stroke();
    ctx.restore();
  },
  drawGauge(ctx, x, y, val, label, pop = 1) {
    if (pop <= 0.01) return;
    const sp = this.squashPop(pop), r = 74;
    ctx.save(); ctx.translate(x, y); ctx.scale(sp.sx, sp.sy);
    this.circle(ctx, 4, 6, r, 'rgba(0,0,0,0.25)', 0);
    this.circle(ctx, 0, 0, r, '#FFFDF7', 5, '#1E1B18');
    const arcs = [['#38BDF8', Math.PI, Math.PI*1.34], ['#43C655', Math.PI*1.34, Math.PI*1.67], ['#EF4444', Math.PI*1.67, Math.PI*2]];
    for (const [col, a0, a1] of arcs) {
      ctx.beginPath(); ctx.arc(0, 0, r*0.73, a0, a1); this.ink(ctx, 14, col); ctx.stroke();
    }
    const ang = Math.PI + this.clamp(val, 0, 1) * Math.PI;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ang)*r*0.64, Math.sin(ang)*r*0.64);
    this.ink(ctx, 6.5, '#1E1B18'); ctx.stroke();
    this.circle(ctx, 0, 0, 10, '#1E1B18', 0);
    if (label) {
      ctx.font = '900 22px "DejaVu Sans", Arial, sans-serif'; ctx.fillStyle = '#1E1B18';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(label).slice(0,10), 0, r*0.42);
    }
    ctx.restore();
  },
  drawTimeSkip(ctx, label, alpha = 1) {
    if (!label || alpha <= 0.01) return;
    ctx.save(); ctx.globalAlpha = this.clamp(alpha, 0, 1);
    const x = 64, y = 165;
    for (let i = 0; i < 2; i++) {
      const tx = x + i * 26;
      ctx.beginPath(); ctx.moveTo(tx, y - 16); ctx.lineTo(tx + 24, y); ctx.lineTo(tx, y + 16); ctx.closePath();
      ctx.fillStyle = '#FFD54F'; ctx.fill(); this.ink(ctx, 3.5, '#1E1B18'); ctx.stroke();
    }
    ctx.font = '800 40px "DejaVu Sans", Arial, sans-serif'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 8; ctx.lineJoin = 'round'; ctx.strokeStyle = '#1E1B18';
    ctx.strokeText(label, x + 62, y + 1); ctx.fillStyle = '#FFFFFF'; ctx.fillText(label, x + 62, y + 1);
    ctx.restore();
  },
  drawFX(ctx, fx, lt, t) {
    if (!fx || fx === 'none') return;
    ctx.save();
    if (fx === 'smoke') {
      for (let i = 0; i < 10; i++) {
        const p = (t * 0.45 + i * 0.1) % 1;
        ctx.globalAlpha = (1 - p) * 0.42;
        this.circle(ctx, 300 + (i*59)%480 + Math.sin(p*5+i)*26, 1180 - p*520, 26 + p*54, '#CBD5E1', 0);
      }
    } else if (fx === 'sparks') {
      for (let i = 0; i < 16; i++) {
        const p = (t * 1.4 + i * 0.17) % 1;
        const sx = 200 + (i * 83) % 680 + Math.sin(t*12+i)*30;
        const sy = 480 + (i * 97) % 650 + p * 180;
        ctx.globalAlpha = 1 - p;
        this.circle(ctx, sx, sy, 6 + (i%3)*3, i%2 ? '#FFE066' : '#FF7A2F', 2, '#1E1B18');
      }
    } else if (fx === 'bubbles') {
      for (let i = 0; i < 14; i++) {
        const p = (t * 0.35 + i * 0.08) % 1;
        const bx = 120 + (i * 77) % 840 + Math.sin(t*3+i)*18;
        const by = 1400 - p * 1100;
        ctx.globalAlpha = 0.55;
        this.circle(ctx, bx, by, 10 + (i%4)*6, 'rgba(224,242,254,0.5)', 2.5, 'rgba(30,27,24,0.4)');
      }
    } else if (fx === 'heat_glow') {
      const a = 0.18 + Math.sin(t * 5) * 0.06;
      const g = ctx.createRadialGradient(540, 960, 80, 540, 960, 760);
      g.addColorStop(0, `rgba(255,120,40,${a})`); g.addColorStop(1, 'rgba(255,80,20,0)');
      ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 1920);
    } else if (fx === 'cold_frost') {
      const g = ctx.createRadialGradient(540, 960, 320, 540, 960, 980);
      g.addColorStop(0, 'rgba(56,189,248,0)'); g.addColorStop(1, 'rgba(56,189,248,0.34)');
      ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 1920);
    } else if (fx === 'speed_lines') {
      ctx.globalAlpha = 0.28; this.ink(ctx, 5, '#FFFFFF');
      for (let i = 0; i < 18; i++) {
        const ang = (i / 18) * Math.PI * 2 + Math.floor(t * 8) * 0.12;
        ctx.beginPath();
        ctx.moveTo(540 + Math.cos(ang)*360, 960 + Math.sin(ang)*520);
        ctx.lineTo(540 + Math.cos(ang)*760, 960 + Math.sin(ang)*1120); ctx.stroke();
      }
    }
    ctx.restore();
  },
  drawImageMotion(ctx, img, cam, lt, dur, alpha = 1) {
    if (!img || alpha <= 0.01) return;
    const p = this.clamp(lt / Math.max(0.1, dur), 0, 1);
    const e = this.easeInOutCubic(p);
    let zoom = 1.04, dx = 0, dy = 0;
    if (cam === 'zoom_in') zoom = this.lerp(1.02, 1.18, e);
    else if (cam === 'zoom_out') zoom = this.lerp(1.18, 1.02, e);
    else if (cam === 'pan_left') { zoom = 1.16; dx = this.lerp(45, -45, e); }
    else if (cam === 'pan_right') { zoom = 1.16; dx = this.lerp(-45, 45, e); }
    else if (cam === 'shake_zoom') {
      zoom = this.lerp(1.04, 1.16, e);
      if (lt < 0.45) { const s = (1 - lt/0.45) * 14; dx = Math.sin(lt*70)*s; dy = Math.cos(lt*55)*s*0.7; }
    } else {
      zoom = this.lerp(1.02, 1.12, e);
    }
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.translate(540 + dx, 960 + dy); ctx.scale(zoom, zoom);
    // Cover-fit square 1024x1024 illustration cleanly into 1080x1920
    const scale = Math.max(1080 / img.width, 1920 / img.height);
    const dw = img.width * scale, dh = img.height * scale;
    ctx.drawImage(img, -dw / 2, -dh / 2, dw, dh);
    ctx.restore();
  },
  drawSubtitles(ctx, groups, t) {
    let active = null;
    for (const g of groups) { if (t >= g.start && t <= g.end) { active = g; break; } }
    if (!active) return;
    ctx.save();
    ctx.font = '900 58px "DejaVu Sans", Arial, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = 12; ctx.strokeStyle = '#0D0D0D';
    ctx.shadowColor = 'rgba(0,0,0,0.48)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 4;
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

def generate_production_plan(script: dict, lines_data: dict) -> list[dict]:
    """Ask Gemini to produce 10-12 2D cel-shaded illustration prompts + synced motion-graphics overlays."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    lines_meta = lines_data.get("lines", [])
    title = str(script.get("title", "")).strip()
    hint = str(script.get("visual_hint", title)).strip()
    n_lines = len(lines_meta)

    if api_key and n_lines:
        numbered = "\n".join(f"{i+1}. ({lm['start']:.1f}s-{lm['end']:.1f}s) {script['lines'][i].get('text', '')}" for i, lm in enumerate(lines_meta) if i < len(script.get("lines", [])))
        prompt = (
            f"You are an elite 2D Cel-Shaded Science Shorts Art Director (clean black-outlined 2D cartoon explainer style).\n"
            f"Episode: {title} (context: {hint})\n"
            f"Turkish narration lines:\n{numbered}\n\n"
            f"Create EXACTLY {n_lines} rich sequential scene objects (1 per narration line) as JSON:\n"
            f"{{\"scenes\": [{{\"prompt\": \"25-40 word English 2D cartoon illustration prompt literally showing that exact line, consistent hero character/world across all scenes, centered in middle vertical third, NO text/numbers\", "
            f"\"camera\": \"zoom_in|zoom_out|pan_left|pan_right|shake_zoom\", "
            f"\"fx\": \"none|smoke|sparks|bubbles|heat_glow|cold_frost|speed_lines\", "
            f"\"badge_text\": \"short 1-3 word Turkish metric/concept pill or empty string\", "
            f"\"badge_color\": \"#FF8C42|#38BDF8|#43C655|#EF4444|#FFD54F\", "
            f"\"arrow\": \"none|down|up|left|right\", "
            f"\"status\": \"none|check|cross\", "
            f"\"time_skip\": \"short Turkish time-skip like gece / 3 gün sonra or empty string\", "
            f"\"gauge_label\": \"optional 1-word Turkish gauge label or empty string\", "
            f"\"gauge_val\": 0.75}}]}}\n\n"
            f"RULES: Include at least 4 crisp Turkish badges (e.g. '35°C', '1000 km/s', 'kalkan aktif'), 2 arrows, 2 checkmarks/crosses, 1 gauge, and matching live FX. Return ONLY valid JSON."
        )
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.55, "responseMimeType": "application/json"}}).encode("utf-8")
        models = [m for m in [os.environ.get("GEMINI_MODEL", "").strip(), *GEMINI_MODELS] if m]
        for model in dict.fromkeys(models):
            try:
                conn = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=60)
                conn.request("POST", f"/v1beta/models/{model}:generateContent?key={api_key}", body=body, headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
                resp = conn.getresponse()
                data = resp.read().decode("utf-8", errors="replace")
                conn.close()
                if resp.status != 200: continue
                raw = "".join(p.get("text", "") for p in json.loads(data).get("candidates", [{}])[0].get("content", {}).get("parts", [])).strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", raw); raw = re.sub(r"\s*```$", "", raw)
                scenes = json.loads(raw).get("scenes", [])
                if isinstance(scenes, list) and len(scenes) == n_lines:
                    print(f"[render_v5] Gemini ({model}) built {len(scenes)} illustrated 2D scenes + motion-graphics plan.", flush=True)
                    return scenes
            except Exception as exc:
                print(f"[render_v5] Gemini {model} failed ({exc}), trying next...", file=sys.stderr, flush=True)

    cams = ["zoom_in", "pan_left", "shake_zoom", "zoom_out", "pan_right"]
    return [{"prompt": f"{hint}, dramatic 2D cartoon scene {i+1}", "camera": cams[i % len(cams)], "fx": "none", "badge_text": "", "badge_color": "#FF8C42", "arrow": "none", "status": "check" if i == n_lines - 1 else "none", "time_skip": "", "gauge_label": "", "gauge_val": 0.5} for i in range(n_lines)]

def call_cloudflare_flux(account_id: str, api_token: str, prompt: str, dest: Path) -> bool:
    path = f"/client/v4/accounts/{account_id.strip()}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    body = json.dumps({"prompt": f"{prompt}, {STYLE_ANCHOR}"[:1800], "steps": 4}).encode("utf-8")
    headers = {"Authorization": f"Bearer {api_token.strip()}", "Content-Type": "application/json", "User-Agent": USER_AGENT}
    for attempt in range(1, 4):
        try:
            conn = http.client.HTTPSConnection("api.cloudflare.com", timeout=90)
            conn.request("POST", path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read().decode("utf-8", errors="replace")
            conn.close()
            if resp.status != 200:
                print(f"[render_v5] Cloudflare HTTP {resp.status} (attempt {attempt})", file=sys.stderr, flush=True)
                time.sleep(2.0 * attempt); continue
            res = json.loads(data)
            b64 = (res.get("result") or {}).get("image") or res.get("image") or ""
            img = base64.b64decode(b64) if b64 else b""
            if len(img) < 5000: raise RuntimeError("Image too small")
            dest.write_bytes(img)
            return True
        except Exception as exc:
            print(f"[render_v5] Cloudflare error (attempt {attempt}): {exc}", file=sys.stderr, flush=True)
            time.sleep(2.0 * attempt)
    return False

def synthesize_studio_sfx(base_audio: Path, lines_meta: list[dict], total_dur: float, out_audio: Path) -> Path:
    beats = [float(lm["start"]) for lm in lines_meta[1:] if 0.5 < float(lm["start"]) < total_dur - 0.5][:10]
    if not beats: return base_audio
    wd = out_audio.parent
    pop, whoosh, chime = wd / "_pop.wav", wd / "_whoosh.wav", wd / "_chime.wav"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=580:duration=0.08", "-af", "asetrate=48000*1.15,aresample=48000,afade=t=in:st=0:d=0.01,afade=t=out:st=0.025:d=0.045,volume=0.15", "-ar", "48000", "-ac", "2", str(pop)], check=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "anoisesrc=color=pink:duration=0.22:amplitude=0.12", "-af", "bandpass=f=700:w=450,afade=t=in:st=0:d=0.06,afade=t=out:st=0.10:d=0.12,volume=0.26", "-ar", "48000", "-ac", "2", str(whoosh)], check=True)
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

def render_v5(project_dir: Path, out_mp4: Path) -> None:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN required")

    script = json.loads((project_dir / "script.json").read_text(encoding="utf-8"))
    lines_data = json.loads((project_dir / "data" / "lines.json").read_text(encoding="utf-8"))
    words_data = json.loads((project_dir / "data" / "words.json").read_text(encoding="utf-8"))
    mix_wav = project_dir / "data" / "mix.wav"
    if not mix_wav.exists(): mix_wav = project_dir / "data" / "narration.wav"
    total_dur = float(lines_data["duration"])
    lines_meta = lines_data["lines"]
    sub_groups = build_subtitle_groups(words_data, total_dur)

    plan = generate_production_plan(script, lines_data)
    work_dir = project_dir / "v5_illustrated"
    work_dir.mkdir(parents=True, exist_ok=True)

    # Generate bespoke 2D cel-shaded illustrations via Cloudflare Flux
    img_b64_list: list[str] = []
    for idx, sc in enumerate(plan):
        dest = work_dir / f"illus_{idx:02d}.jpg"
        if not (dest.exists() and dest.stat().st_size > 5000):
            ok = call_cloudflare_flux(account_id, api_token, str(sc.get("prompt", "")), dest)
            if ok:
                print(f"[render_v5] Generated 2D illustration {idx+1}/{len(plan)}: {dest.name} ({dest.stat().st_size//1024} KB)", flush=True)
        img_b64_list.append(base64.b64encode(dest.read_bytes()).decode("ascii") if dest.exists() else "")

    valid_b64 = [b for b in img_b64_list if b]
    if len(valid_b64) < 3:
        raise RuntimeError("Too few 2D illustrations generated")
    for i, b in enumerate(img_b64_list):
        if not b: img_b64_list[i] = valid_b64[i % len(valid_b64)]

    # Build timeline segments aligned to narration
    timeline = []
    for i, lm in enumerate(lines_meta):
        s0 = float(lm["start"]) if i > 0 else 0.0
        s1 = float(lines_meta[i + 1]["start"]) if i + 1 < len(lines_meta) else total_dur + 0.15
        sc = plan[i] if i < len(plan) else {}
        timeline.append({
            "start": s0, "end": max(s0 + 0.5, s1), "idx": i,
            "camera": sc.get("camera", "zoom_in"),
            "fx": sc.get("fx", "none"),
            "badge_text": sc.get("badge_text", ""),
            "badge_color": sc.get("badge_color", "#FF8C42"),
            "arrow": sc.get("arrow", "none"),
            "status": sc.get("status", "none"),
            "time_skip": sc.get("time_skip", ""),
            "gauge_label": sc.get("gauge_label", ""),
            "gauge_val": float(sc.get("gauge_val", 0.6) or 0.6),
        })

    html_path = work_dir / "stage_v5.html"
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;overflow:hidden;background:#111;}}canvas{{display:block;width:1080px;height:1920px;}}</style></head><body><canvas id="c" width="1080" height="1920"></canvas><script>
const TIMELINE = {json.dumps(timeline, ensure_ascii=False)};
const SUBS = {json.dumps(sub_groups, ensure_ascii=False)};
const DUR = {total_dur:.4f};
const IMGS_B64 = {json.dumps(img_b64_list)};
{COMPOSITOR_JS}
const IMGS = IMGS_B64.map(b => {{ const im = new Image(); im.src = 'data:image/jpeg;base64,' + b; return im; }});
const ctx = document.getElementById('c').getContext('2d');
ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
window.imagesReady = () => IMGS.every(im => im.complete && im.naturalWidth > 0);
window.renderAt = function(t) {{
  ctx.fillStyle = '#111'; ctx.fillRect(0, 0, 1080, 1920);
  let curIdx = TIMELINE.length - 1;
  for (let i = 0; i < TIMELINE.length; i++) {{ if (t < TIMELINE[i].end) {{ curIdx = i; break; }} }}
  const seg = TIMELINE[curIdx];
  const lt = Math.max(0, t - seg.start);
  const segDur = Math.max(0.5, seg.end - seg.start);
  const xfade = 0.28;
  // Crossfade from previous illustration cleanly
  if (curIdx > 0 && lt < xfade) {{
    const prev = TIMELINE[curIdx - 1];
    K.drawImageMotion(ctx, IMGS[prev.idx], prev.camera, prev.end - prev.start, prev.end - prev.start, 1);
    K.drawImageMotion(ctx, IMGS[seg.idx], seg.camera, lt, segDur, K.easeOutCubic(lt / xfade));
  }} else {{
    K.drawImageMotion(ctx, IMGS[seg.idx], seg.camera, lt, segDur, 1);
  }}
  // Live 30fps FX layer
  K.drawFX(ctx, seg.fx, lt, t);
  // Subtle warm studio vignette
  const vg = ctx.createRadialGradient(540, 960, 400, 540, 960, 1180);
  vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(12,10,8,0.28)');
  ctx.fillStyle = vg; ctx.fillRect(0, 0, 1080, 1920);
  // Live 8-Civciv motion-graphics overlays
  const pop = K.clamp((lt - 0.18) / 0.42, 0, 1);
  if (seg.time_skip) K.drawTimeSkip(ctx, seg.time_skip, K.easeOutCubic(K.clamp(lt / 0.3, 0, 1)));
  if (seg.badge_text) K.drawBadge(ctx, 540, 320, seg.badge_text, seg.badge_color || '#FF8C42', pop);
  if (seg.arrow && seg.arrow !== 'none') K.drawArrow(ctx, seg.arrow, '#FFD54F', pop);
  if (seg.status === 'check') K.drawCheck(ctx, 920, 320, pop, false);
  else if (seg.status === 'cross') K.drawCheck(ctx, 920, 320, pop, true);
  if (seg.gauge_label) K.drawGauge(ctx, 165, 360, seg.gauge_val * K.easeOutCubic(pop), seg.gauge_label, pop);
  // Clean yellow top progress bar
  ctx.fillStyle = 'rgba(255,213,79,0.92)'; ctx.fillRect(0, 0, 1080 * K.clamp(t / Math.max(0.1, DUR), 0, 1), 10);
  // Exact 8-Civciv clean white bold black-outlined Turkish subtitles
  K.drawSubtitles(ctx, SUBS, t);
  return true;
}};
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
        for _ in range(30):
            r = cdp.call("Runtime.evaluate", {"expression": "window.imagesReady()", "returnByValue": True})
            if r.get("result", {}).get("value") is True: break
            time.sleep(0.15)

        fps = 30
        total_frames = max(30, int(round((total_dur + 0.15) * fps)))
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        ff = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-", "-i", str(final_audio), "-map", "0:v", "-map", "1:a", "-t", f"{total_dur+0.15:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out_mp4)], stdin=subprocess.PIPE)
        for f_idx in range(total_frames):
            t_sec = f_idx / fps
            cdp.call("Runtime.evaluate", {"expression": f"window.renderAt({t_sec:.4f})"})
            shot = cdp.call("Page.captureScreenshot", {"format": "jpeg", "quality": 93})
            ff.stdin.write(base64.b64decode(shot["data"]))
        ff.stdin.close()
        if ff.wait() != 0: raise RuntimeError("FFmpeg encode failed")
        print(f"RENDER_OK {out_mp4} ({out_mp4.stat().st_size//1024} KB, {total_frames} frames @ 30fps, v5 Illustrated 2D + Live Motion-Graphics)", flush=True)
    finally:
        if cdp: cdp.close()
        proc.terminate()
        try: proc.wait(timeout=5)
        except Exception: proc.kill()

def main() -> int:
    if len(sys.argv) != 3: return 2
    render_v5(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
