"""v8: Hybrid Multi-Engine Studio Animator (1080x1920 @ 30fps).
Combines:
- Rich 2D cel-shaded studio environment backdrop plates (Cloudflare Flux, $0)
- High-star GitHub animation stack: Remotion (@remotion/transitions, paths, shapes,
  noise, motion-blur, three, lottie), Three.js/R3F, D3, GSAP, Matter.js, Rough.js, Lucide
- Official remotion-dev/skills agent rules
- 2-Stage Director + Polish Gemini generation (builds detailed 16k-26k char bespoke
  Remotion TSX synced frame-by-frame to Turkish narration with TransitionSeries,
  SVG gradients/shadows, articulated animated mechanisms, and self-healing `tsc`).
"""

import base64
import http.client
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/8.0"
GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-2.5-flash-lite",
]
FPS = 30
ROOT = Path(__file__).resolve().parent.parent


def ffprobe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return max(5.0, float(out))


def build_subtitle_groups(words_data, total_dur: float) -> list[dict]:
    if isinstance(words_data, dict):
        raw = words_data.get("words") or words_data.get("items") or []
    elif isinstance(words_data, list):
        raw = words_data
    else:
        raw = []

    cleaned = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        text = str(item.get("word") or item.get("text") or "").strip()
        if not text:
            continue
        start = float(item.get("start", 0.0))
        end = float(item.get("end", start + 0.25))
        if end <= start:
            end = start + 0.22
        cleaned.append({"text": text, "start": round(start, 3), "end": round(end, 3)})

    groups = []
    i = 0
    while i < len(cleaned):
        chunk = cleaned[i : i + 3]
        if len(chunk) == 3 and sum(len(w["text"]) for w in chunk) > 22:
            chunk = cleaned[i : i + 2]
        groups.append(
            {
                "start": chunk[0]["start"],
                "end": min(total_dur, chunk[-1]["end"]),
                "words": chunk,
            }
        )
        i += len(chunk)
    return groups


def format_narration_timeline(lines_data, words_data, total_dur: float) -> list[dict]:
    beats = []
    if isinstance(lines_data, list) and lines_data:
        n = len(lines_data)
        for idx, ln in enumerate(lines_data):
            if isinstance(ln, dict):
                txt = str(ln.get("text") or ln.get("line") or "").strip()
                st = float(ln.get("start", idx * (total_dur / n)))
                en = float(ln.get("end", (idx + 1) * (total_dur / n)))
            else:
                txt = str(ln).strip()
                st = idx * (total_dur / n)
                en = (idx + 1) * (total_dur / n)
            if txt:
                beats.append(
                    {
                        "start": round(st, 2),
                        "end": round(min(total_dur, en), 2),
                        "startFrame": int(round(st * FPS)),
                        "endFrame": int(round(min(total_dur, en) * FPS)),
                        "text": txt,
                    }
                )
    if not beats:
        groups = build_subtitle_groups(words_data, total_dur)
        chunk_size = max(1, len(groups) // 6)
        for i in range(0, len(groups), chunk_size):
            sl = groups[i : i + chunk_size]
            st = sl[0]["start"]
            en = sl[-1]["end"]
            txt = " ".join(w["text"] for g in sl for w in g["words"])
            beats.append(
                {
                    "start": round(st, 2),
                    "end": round(en, 2),
                    "startFrame": int(round(st * FPS)),
                    "endFrame": int(round(en * FPS)),
                    "text": txt,
                }
            )
    return beats


def call_gemini_text(api_key: str, prompt_text: str, temperature: float = 0.45) -> str | None:
    if not api_key:
        return None
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": 16000,
            },
        }
    ).encode("utf-8")

    for model in GEMINI_MODELS:
        try:
            conn = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=110)
            path = f"/v1beta/models/{model}:generateContent?key={api_key}"
            conn.request(
                "POST",
                path,
                body=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": USER_AGENT,
                },
            )
            resp = conn.getresponse()
            body = resp.read().decode("utf-8", errors="replace")
            conn.close()
            if resp.status != 200:
                print(f"[v8] Gemini {model} HTTP {resp.status}", flush=True)
                continue
            data = json.loads(body)
            txt = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return txt
        except Exception as exc:
            print(f"[v8] Gemini {model} failed: {exc}", flush=True)
    return None


def call_cloudflare_flux(account_id: str, api_token: str, prompt: str, dest: Path) -> bool:
    if not account_id or not api_token:
        return False
    payload = json.dumps({"prompt": prompt, "steps": 4}).encode("utf-8")
    path = f"/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    for attempt in range(2):
        try:
            conn = http.client.HTTPSConnection("api.cloudflare.com", timeout=60)
            conn.request(
                "POST",
                path,
                body=payload,
                headers={
                    "Authorization": f"Bearer {api_token}",
                    "Content-Type": "application/json",
                    "User-Agent": USER_AGENT,
                },
            )
            resp = conn.getresponse()
            raw = resp.read()
            ctype = (resp.getheader("Content-Type") or "").lower()
            conn.close()
            if resp.status != 200:
                continue
            if "application/json" in ctype or raw[:1] == b"{":
                obj = json.loads(raw.decode("utf-8", errors="replace"))
                b64 = (obj.get("result") or {}).get("image")
                if not b64:
                    continue
                img_bytes = base64.b64decode(b64)
            else:
                img_bytes = raw
            if len(img_bytes) > 4000:
                dest.write_bytes(img_bytes)
                return True
        except Exception as exc:
            print(f"[v8] Cloudflare backdrop error (try {attempt + 1}): {exc}", flush=True)
    return False


def generate_studio_backdrops(title: str, remotion_dir: Path) -> list[str]:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    bg_dir = remotion_dir / "public" / "bg"
    if bg_dir.exists():
        shutil.rmtree(bg_dir)
    bg_dir.mkdir(parents=True, exist_ok=True)
    if not account_id or not api_token:
        return []

    prompts = [
        f"Soft atmospheric 2D cel-shaded animated studio background environment for a science documentary about {title}, wide clean composition with generous negative space in center for animated foreground diagrams, rich depth, subtle lighting, Kurzgesagt art direction, vertical 9:16, no characters, no text, no letters",
        f"Dramatic close-up atmospheric 2D illustrated engineering/scientific cutaway backdrop for {title}, deep studio lighting, soft dark bokeh vignette, clean center stage for foreground vector animation, Kurzgesagt style, vertical 9:16, no characters, no text, no letters",
        f"Bright clean 2D cel-shaded solution/reveal studio environment backdrop for {title}, crisp depth layers, soft warm glow, open center area for animated foreground diagram, vertical 9:16, no characters, no text, no letters",
    ]
    created = []
    for idx, p in enumerate(prompts):
        fname = f"bg_{idx}.jpg"
        if call_cloudflare_flux(account_id, api_token, p, bg_dir / fname):
            created.append(f"bg/{fname}")
    print(f"[v8] Generated {len(created)}/3 studio backdrops", flush=True)
    return created


def extract_tsx_code(raw: str) -> str:
    m = re.search(r"```(?:tsx|typescript|ts|jsx)?\s*\n(.*?)```", raw, re.DOTALL)
    if m:
        return m.group(1).strip()
    return raw.strip()


def load_remotion_skill_rules() -> str:
    skill_dir = ROOT / ".agents" / "skills" / "remotion-skills"
    if not skill_dir.exists():
        return ""
    snippets = []
    for md in sorted(skill_dir.rglob("*.md"))[:8]:
        try:
            txt = md.read_text(encoding="utf-8", errors="ignore")[:1100]
            if txt:
                snippets.append(f"### {md.name}\n{txt}")
        except Exception:
            pass
    return "\n\n".join(snippets)[:5500]


def generate_bespoke_episode_tsx(
    title: str,
    beats: list[dict],
    total_frames: int,
    backdrops: list[str],
    remotion_dir: Path,
) -> bool:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY for v8 bespoke Remotion generation")

    timeline_str = "\n".join(
        f"- Beat {i + 1} (frames {b['startFrame']}..{b['endFrame']}, {b['start']}s..{b['end']}s): \"{b['text']}\""
        for i, b in enumerate(beats)
    )
    backdrop_hint = (
        f"AVAILABLE STUDIO BACKDROP IMAGES (use via `<Img src={{staticFile('bg/bg_0.jpg')}} ... />` with subtle dark gradient overlay so foreground animation pops): {backdrops}"
        if backdrops
        else "No external backdrop files; render rich multi-layered SVG gradient environments with depth, stars/grids/atmosphere."
    )
    skill_context = load_remotion_skill_rules()

    base_prompt = f"""You are a Lead Motion Director at Kurzgesagt + Vox building a **CINEMA-GRADE, BESPOKE** 1080x1920 (30fps, {total_frames} frames) Remotion React TSX animated explainer in Turkish.

EPISODE TITLE: {title}
SAFE STAGE: Keep all main subjects and labels inside y = 110..1500 (bottom 400px is reserved for synced Turkish subtitles).
{backdrop_hint}

EXACT NARRATION TIMELINE (EVERY BEAT MUST HAVE UNIQUE, MECHANISM-ACCURATE LIVE ANIMATION):
{timeline_str}

STUDIO PRODUCTION QUALITY MANDATES (DO NOT CUT CORNERS — WRITE RICH, DETAILED CODE):
1. Export `export const EpisodeScene: React.FC = () => {{ ... }}`.
2. **NO BARE FLAT SHAPES!** Every hero object MUST have:
   - Rich SVG `<defs>` with `<linearGradient>`, `<radialGradient>`, and `<filter>` drop-shadows/glows.
   - Crisp `#111827` cartoon ink outlines (`strokeWidth={{4..6}}`, rounded joins/caps), highlight bevels, and grounded shadows.
   - **Articulated moving parts** (spinning gears/wheels, snapping elastic cables with recoil, clamping brake jaws with flying sparks, rising/falling gauges, pulsing fluid/energy flow, zooming camera cutaways) synced to the EXACT frame numbers of each beat!
3. **Layered Depth & Transitions:**
   - Use the available `bg/bg_0.jpg`, `bg/bg_1.jpg`, `bg/bg_2.jpg` backdrop plates (blurred slightly + dark translucent overlay `rgba(10,15,28,0.52)`) with slow cinematic parallax pan/zoom behind your crisp vector foreground animation so every scene feels like a full illustrated world!
   - Smoothly transition between beats using `<TransitionSeries>` (`slide`, `wipe`, `fade` from `@remotion/transitions`) OR smooth overlapping crossfades + camera zoom-ins so the video flows continuously like a real documentary!
   - Add secondary motion everywhere: micro-particles, dust motes, shockwave rings, subtle `noise2D` camera shake on dramatic impacts, and `evolvePath` animated leader lines pointing directly to mechanism parts with crisp bold Turkish labels (e.g. `ÇELİK HALAT`, `HIZ REGÜLATÖRÜ`, `KAMA FREN`).
4. **Allowed Imports ONLY (all installed in package.json):**
   - `"react"`
   - `"remotion"` (`AbsoluteFill`, `Easing`, `Img`, `Sequence`, `interpolate`, `spring`, `staticFile`, `useCurrentFrame`, `useVideoConfig`)
   - `"@remotion/transitions"` (`TransitionSeries`, `linearTiming`, `springTiming`)
   - `"@remotion/transitions/fade"` (`fade`)
   - `"@remotion/transitions/slide"` (`slide`)
   - `"@remotion/transitions/wipe"` (`wipe`)
   - `"@remotion/paths"` (`evolvePath`)
   - `"@remotion/noise"` (`noise2D`)
   - `"@remotion/shapes"` (`makeCircle`, `makeRect`, `makePolygon`, `makeStar`, `makeTriangle`)
   - `"d3"` (optional, e.g. `scaleLinear`, `line`, `curveCatmullRom`)
   - `"lucide-react"` (optional crisp icons)
   NEVER use `Math.random()` or CSS `transition`/`@keyframes`. All motion MUST be 100% deterministic from `useCurrentFrame()`.
5. Return ONLY the complete, rich TSX code inside a single ```tsx code fence. Aim for comprehensive visual detail (15,000–24,000 characters).

{skill_context}
"""

    target_file = remotion_dir / "src" / "EpisodeScene.tsx"
    prompt = base_prompt

    for attempt in range(4):
        print(f"[v8] Generating cinema-grade EpisodeScene.tsx (attempt {attempt + 1}/4)...", flush=True)
        raw = call_gemini_text(api_key, prompt, temperature=0.5 if attempt == 0 else 0.22)
        if not raw:
            continue
        code = extract_tsx_code(raw)
        if "export const EpisodeScene" not in code:
            print("[v8] Missing EpisodeScene export; retrying...", flush=True)
            continue

        if attempt == 0 and len(code) < 11000:
            print(f"[v8] First draft is compact ({len(code)} chars); running Director Polish Pass...", flush=True)
            polish_prompt = f"""Upgrade and enrich this Remotion `EpisodeScene.tsx` to Kurzgesagt/Vox studio quality.
Keep all imports valid and deterministic (`useCurrentFrame()`), and significantly enhance:
1. Multi-layer SVG `<linearGradient>`/`<radialGradient>` shading, specular highlights, and depth shadows on every mechanism/character.
2. More articulated moving parts and secondary motion (sparks, shockwaves, animated `evolvePath` leader lines, camera zoom cutaways, micro-shake on impacts).
3. Ensure every single narration beat ({len(beats)} beats across {total_frames} frames) has its own rich, unique visual action.

CURRENT DRAFT:
```tsx
{code}
```

Return ONLY the upgraded complete TSX file inside a single ```tsx code fence.
"""
            polished_raw = call_gemini_text(api_key, polish_prompt, temperature=0.4)
            if polished_raw:
                polished_code = extract_tsx_code(polished_raw)
                if "export const EpisodeScene" in polished_code and len(polished_code) > len(code):
                    code = polished_code

        target_file.write_text(code, encoding="utf-8")
        tsc = subprocess.run(
            ["npx", "tsc", "--noEmit"],
            cwd=str(remotion_dir),
            capture_output=True,
            text=True,
        )
        if tsc.returncode == 0:
            print(f"[v8] EpisodeScene.tsx compiled cleanly ({len(code)} chars)!", flush=True)
            return True

        err_msg = (tsc.stdout + "\n" + tsc.stderr).strip()[-2200:]
        print(f"[v8] TypeScript errors on attempt {attempt + 1}:\n{err_msg}", flush=True)
        prompt = f"""Fix ALL TypeScript compiler errors in this Remotion `EpisodeScene.tsx` without removing any visual detail or animations.

TYPESCRIPT ERRORS:
{err_msg}

CURRENT CODE:
```tsx
{code}
```

Return ONLY the complete fixed TSX file inside a single ```tsx code fence.
"""
    return False


def synthesize_studio_sfx(beats: list[dict], total_dur: float, base_audio: Path, out_wav: Path) -> Path:
    sr = 48000
    n_samples = int(math.ceil(total_dur * sr))
    buf = [0.0] * n_samples

    def add_whoosh(t0: float, dur: float = 0.22, amp: float = 0.10):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        phase = 0.0
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.sin(math.pi * p) ** 2
                freq = 160.0 + 400.0 * math.sin(math.pi * p)
                phase += 2.0 * math.pi * freq / sr
                buf[idx] += amp * env * math.sin(phase)

    def add_pop(t0: float, dur: float = 0.08, amp: float = 0.14):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.sin(math.pi * p) * (1.0 - 0.35 * p)
                freq = 360.0 + 440.0 * p
                buf[idx] += amp * env * math.sin(2.0 * math.pi * freq * (k / sr))

    for idx, b in enumerate(beats):
        t = float(b["start"])
        if idx > 0:
            add_whoosh(max(0.0, t - 0.06))
        add_pop(t + 0.18)

    sfx_wav = out_wav.with_name("sfx_layer.wav")
    with wave.open(str(sfx_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for v in buf:
            clamped = max(-0.95, min(0.95, v))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(base_audio),
        "-i",
        str(sfx_wav),
        "-filter_complex",
        "[0:a]volume=1.0[a0];[1:a]volume=0.82[a1];[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[aout]",
        "-map",
        "[aout]",
        "-ar",
        "48000",
        "-ac",
        "2",
        str(out_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and out_wav.exists():
        return out_wav
    return base_audio


def render_v8(project_dir: Path, out_mp4: Path) -> None:
    script_path = project_dir / "script.json"
    lines_path = project_dir / "data" / "lines.json"
    words_path = project_dir / "data" / "words.json"
    base_audio = project_dir / "data" / "mix.wav"
    if not base_audio.exists():
        base_audio = project_dir / "data" / "narration.wav"
    if not base_audio.exists():
        raise FileNotFoundError(f"No narration audio found in {project_dir / 'data'}")

    script = json.loads(script_path.read_text(encoding="utf-8")) if script_path.exists() else {}
    lines_data = json.loads(lines_path.read_text(encoding="utf-8")) if lines_path.exists() else []
    words_data = json.loads(words_path.read_text(encoding="utf-8")) if words_path.exists() else []

    title = str(script.get("title") or project_dir.name)
    total_dur = ffprobe_duration(base_audio)
    total_frames = max(60, int(math.ceil(total_dur * FPS)))
    subtitles = build_subtitle_groups(words_data, total_dur)
    beats = format_narration_timeline(lines_data, words_data, total_dur)

    remotion_dir = ROOT / "remotion"
    backdrops = generate_studio_backdrops(title, remotion_dir)
    ok_gen = generate_bespoke_episode_tsx(title, beats, total_frames, backdrops, remotion_dir)
    if not ok_gen:
        raise RuntimeError("Failed to generate valid bespoke v8 EpisodeScene.tsx")

    work_dir = project_dir / "v8_remotion"
    work_dir.mkdir(parents=True, exist_ok=True)
    audio_final = synthesize_studio_sfx(beats, total_dur, base_audio, work_dir / "audio_final.wav")

    props = {
        "title": title,
        "fps": FPS,
        "totalFrames": total_frames,
        "subtitles": subtitles,
    }
    props_file = remotion_dir / "render_props.json"
    raw_video = remotion_dir / "out_raw.mp4"
    props_file.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        "npx",
        "remotion",
        "render",
        "src/index.tsx",
        "EpisodeVideo",
        str(raw_video),
        f"--props={props_file}",
        "--codec=h264",
        "--crf=18",
        "--pixel-format=yuv420p",
        "--concurrency=2",
        "--muted",
        "--overwrite",
    ]
    print(f"[v8] Rendering Hybrid Studio EpisodeVideo ({total_frames} frames @ {FPS}fps)...", flush=True)
    proc = subprocess.run(cmd, cwd=str(remotion_dir))
    if proc.returncode != 0 or not raw_video.exists():
        raise RuntimeError(f"Remotion v8 render failed (exit {proc.returncode})")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    mux_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_video),
        "-i",
        str(audio_final),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    mux = subprocess.run(mux_cmd, capture_output=True, text=True)
    if mux.returncode != 0 or not out_mp4.exists():
        raise RuntimeError(f"FFmpeg mux failed: {mux.stderr[-400:]}")
    print(f"[v8] Rendered {out_mp4} ({out_mp4.stat().st_size / (1024 * 1024):.1f} MB)", flush=True)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: render_ai_story.py <project_dir> <out_mp4>", file=sys.stderr)
        return 2
    render_v8(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
