"""2D Cel-Shaded Studio Engine (1080x1920 @ 30fps) with StudioKit + Center-Stage Visual QA Gate.
Reads exact Whisper timestamps from data/words.json ({w, line, s, e}) and
data/lines.json ({duration, lines: [{i, text, start, end}]}), builds a contiguous
frame-accurate timeline, generates a bespoke 2D cel-shaded Remotion scene using
the channel's StudioKit design system, validates TypeScript (`npx tsc --noEmit`),
runs a center-stage visual QA gate (verifying non-blank hero art + real motion),
and muxes event-driven SFX.
"""

import http.client
import json
import math
import os
import re
import struct
import subprocess
import sys
import wave
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/studio-2d"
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
        text = str(
            item.get("w") or item.get("word") or item.get("text") or ""
        ).strip()
        if not text:
            continue
        start = float(item.get("s") if "s" in item else item.get("start", 0.0))
        end = float(item.get("e") if "e" in item else item.get("end", start + 0.25))
        if end <= start:
            end = start + 0.22
        cleaned.append(
            {"text": text, "start": round(start, 3), "end": round(end, 3)}
        )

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


def format_narration_timeline(
    lines_data, words_data, total_dur: float, total_frames: int
) -> list[dict]:
    raw_lines = []
    if isinstance(lines_data, dict) and isinstance(lines_data.get("lines"), list):
        raw_lines = lines_data["lines"]
    elif isinstance(lines_data, list):
        raw_lines = lines_data

    beats = []
    if raw_lines:
        n = len(raw_lines)
        for idx, ln in enumerate(raw_lines):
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

    if beats:
        beats[0]["startFrame"] = 0
        for i in range(len(beats) - 1):
            next_start = max(beats[i]["startFrame"] + 15, beats[i + 1]["startFrame"])
            beats[i]["endFrame"] = next_start
            beats[i + 1]["startFrame"] = next_start
        beats[-1]["endFrame"] = max(beats[-1]["startFrame"] + 15, total_frames)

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
                print(f"[studio] Gemini {model} HTTP {resp.status}", flush=True)
                continue
            data = json.loads(body)
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as exc:
            print(f"[studio] Gemini {model} failed: {exc}", flush=True)
    return None


def extract_tsx_code(raw: str) -> str:
    m = re.search(r"```(?:tsx|typescript|ts|jsx)?\s*\n(.*?)```", raw, re.DOTALL)
    if m:
        return m.group(1).strip()
    return raw.strip()


def generate_episode_tsx(
    title: str,
    visual_theme: str,
    beats: list[dict],
    total_frames: int,
    remotion_dir: Path,
) -> bool:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    stage_theme = "navy" if visual_theme == "space" else "cream"
    timeline_str = "\n".join(
        f"- Beat {i + 1} (frames {b['startFrame']}..{b['endFrame']}, {b['start']}s..{b['end']}s): \"{b['text']}\""
        for i, b in enumerate(beats)
    )

    base_prompt = f"""You are the Lead 2D Cel-Shaded Animator for a top Turkish science Shorts channel (style: 2D cel-shaded explainer with bold #141414 ink outlines, 2-tone shading, and crystal-clear Problem -> Solution visual storytelling).

EPISODE TITLE: {title}
STAGE THEME: "{stage_theme}"
FORMAT: 1080x1920 vertical 9:16, {FPS} fps, total {total_frames} frames.
SAFE VISUAL STAGE: Keep ALL hero illustrations, gauges, stamps, and callout pills inside y = 140..1360 (y = 1380..1920 is reserved for synced Turkish subtitles and Shorts UI).

EXACT CONTIGUOUS NARRATION TIMELINE ({len(beats)} beats — ANIMATE EVERY BEAT IN EXACT SYNC):
{timeline_str}

USE OUR CHANNEL'S DESIGN SYSTEM (`./StudioKit`) SO EVERY VIDEO LOOKS LIKE ONE PROFESSIONAL STUDIO:
Available exports from `"./StudioKit"`:
- `INK` ("#141414"), `FONT`
- `COLORS`: flat hex string map (`COLORS.yellow`, `COLORS.red`, `COLORS.green`, `COLORS.blue`, `COLORS.orange`, `COLORS.purple`, `COLORS.cream`, `COLORS.navy`, `COLORS.slate`, `COLORS.white`, `COLORS.ink`) — use `COLORS.*` directly in SVG `fill` / `stroke`!
- `<StudioStage theme="{stage_theme}" headerTag="SHORT TURKISH TAG">...</StudioStage>`
- `<BeatLayer startFrame={{startF}} endFrame={{endF}}>{{(localFrame, duration) => ( ... )}}</BeatLayer>`
- `<CalloutPill text="35°C" x={{540}} y={{240}} color="yellow|red|green|blue|orange|white|dark" localFrame={{localFrame}} />`
- `<TimeSkipBanner label="8 DAKİKA SONRA" localFrame={{localFrame}} />`
- `<CurvedArrow d="M 320 340 Q 440 280 510 420" localFrame={{localFrame}} />` (inside `<svg>`)
- `<DialGauge x={{820}} y={{320}} label="HIZ" valueText="0 km/s" percent={{15}} localFrame={{localFrame}} />` (inside `<svg>`)
- `<StatusStamp x={{880}} y={{1200}} kind="check|cross" localFrame={{localFrame}} />` (inside `<svg>`)
- `<CuteEyes x={{540}} y={{700}} mood="normal|worried|happy" localFrame={{localFrame}} scale={{1.2}} />` (inside `<svg>`)

STRICT TYPESCRIPT RULES (ZERO COMPILE ERRORS ON FIRST TRY):
- NEVER import `PALETTE` for SVG `fill`/`stroke` — always use `COLORS.red`, `COLORS.yellow`, `COLORS.blue`, etc. (all are plain hex strings).
- For Remotion `Easing`, ONLY use `Easing.in(Easing.quad)`, `Easing.out(Easing.cubic)`, `Easing.inOut(Easing.ease)` — NEVER `Easing.inQuad` or `Easing.outQuad` (those do not exist in Remotion).
- Every `interpolate(...)` call MUST include `{{ extrapolateLeft: "clamp", extrapolateRight: "clamp" }}`.
- Allowed imports ONLY:
  - `"react"`
  - `"remotion"` (`Easing`, `interpolate`, `spring`, `useCurrentFrame`, `useVideoConfig`)
  - `"@remotion/paths"` (`evolvePath`)
  - `"@remotion/noise"` (`noise2D`)
  - `"./StudioKit"` (`StudioStage`, `BeatLayer`, `CalloutPill`, `TimeSkipBanner`, `CurvedArrow`, `DialGauge`, `StatusStamp`, `CuteEyes`, `COLORS`, `INK`, `FONT`)
- NEVER use `Math.random()`, external images, or CSS transitions/keyframes.

MANDATORY CRAFT RULES:
1. Export `export const EpisodeScene: React.FC = () => {{ ... }}` wrapped in `<StudioStage theme="{stage_theme}" headerTag="...">`.
2. Wrap each beat in `<BeatLayer startFrame={{...}} endFrame={{...}}>` containing a full `<svg viewBox="0 0 1080 1920" width="1080" height="1920">` plus optional `<CalloutPill>` / `<TimeSkipBanner>` overlays.
3. Draw detailed, recognizable 2D cel-shaded hero illustrations in the center stage (`y = 220..1280`) with SVG `<defs>` gradients, grounded oval contact shadows, highlight bevels, bold `stroke={{INK}}` (`strokeWidth={{4.5}}` to `6`), and continuous physics/motion driven by `localFrame` + `spring()` + `interpolate()` + `noise2D()`.
4. Show the **PROBLEM** visibly (red alert glow, `<StatusStamp kind="cross" />`, shaking/breaking parts) and the **SOLUTION** visibly (green glow, `<StatusStamp kind="check" />`, `<DialGauge>`, `<CurvedArrow>` pointing right at the mechanism).
5. Return ONLY the complete, valid TSX code inside a single ```tsx code fence.
"""

    target_file = remotion_dir / "src" / "EpisodeScene.tsx"
    prompt = base_prompt

    for attempt in range(3):
        print(f"[studio] Generating StudioKit EpisodeScene.tsx ({len(beats)} beats, attempt {attempt + 1}/3)...", flush=True)
        raw = call_gemini_text(api_key, prompt, temperature=0.45 if attempt == 0 else 0.2)
        if not raw:
            continue
        code = extract_tsx_code(raw)
        if "export const EpisodeScene" not in code:
            continue

        target_file.write_text(code, encoding="utf-8")
        tsc = subprocess.run(
            ["npx", "tsc", "--noEmit"],
            cwd=str(remotion_dir),
            capture_output=True,
            text=True,
        )
        if tsc.returncode == 0:
            print(f"[studio] EpisodeScene.tsx compiled cleanly ({len(code)} chars)!", flush=True)
            return True

        err_msg = (tsc.stdout + "\n" + tsc.stderr).strip()[-2000:]
        print(f"[studio] TypeScript errors on attempt {attempt + 1}:\n{err_msg}", flush=True)
        prompt = f"""Fix ALL TypeScript errors in this Remotion `EpisodeScene.tsx` while keeping all StudioKit usage and animations intact.
Remember: use `COLORS.*` (flat hex strings) for SVG fill/stroke, and `Easing.in(Easing.quad)` / `Easing.out(Easing.cubic)` for Remotion Easing.

ERRORS:
{err_msg}

CODE:
```tsx
{code}
```

Return ONLY the fixed TSX inside a single ```tsx code fence.
"""
    return False


def verify_video_visual_quality(video_path: Path, total_dur: float) -> None:
    """Center-stage visual QA gate: crops y=200..1300 (excluding subtitles) across 20%/50%/80%
    and verifies BOTH rich non-blank illustration diversity AND real inter-frame motion."""
    samples = []
    for pct in (0.20, 0.50, 0.80):
        t = max(0.5, min(total_dur - 0.5, total_dur * pct))
        cmd = [
            "ffmpeg",
            "-ss",
            f"{t:.2f}",
            "-i",
            str(video_path),
            "-vframes",
            "1",
            "-vf",
            "crop=900:1100:90:200,scale=90:110",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
        res = subprocess.run(cmd, capture_output=True)
        if res.returncode == 0 and len(res.stdout) >= 90 * 110 * 3:
            samples.append(res.stdout)

    if len(samples) < 3:
        print("[studio-qa] Warning: could not extract all 3 QA frames", flush=True)
        return

    diversities = []
    for buf in samples:
        vals = buf[::15]
        mean = sum(vals) / len(vals)
        mad = sum(abs(v - mean) for v in vals) / len(vals)
        diversities.append(mad)
    avg_div = sum(diversities) / len(diversities)

    diffs = []
    for a, b in ((samples[0], samples[1]), (samples[1], samples[2])):
        step = 15
        d = sum(abs(a[i] - b[i]) for i in range(0, len(a), step)) / (len(a) / step)
        diffs.append(d)
    avg_diff = sum(diffs) / len(diffs)

    print(
        f"[studio-qa] Center-stage richness={avg_div:.2f}, motion diff={avg_diff:.2f} (20%/50%/80%)",
        flush=True,
    )
    if avg_div < 4.0:
        raise RuntimeError(f"Visual QA gate failed: center stage appears blank (richness={avg_div:.2f})")
    if avg_diff < 2.0:
        raise RuntimeError(f"Visual QA gate failed: center stage appears frozen (diff={avg_diff:.2f})")


def synthesize_event_sfx(beats: list[dict], total_dur: float, base_audio: Path, out_wav: Path) -> Path:
    sr = 48000
    n_samples = int(math.ceil(total_dur * sr))
    buf = [0.0] * n_samples

    def add_whoosh(t0: float, dur: float = 0.20, amp: float = 0.09):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        phase = 0.0
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.sin(math.pi * p) ** 2
                freq = 160.0 + 380.0 * math.sin(math.pi * p)
                phase += 2.0 * math.pi * freq / sr
                buf[idx] += amp * env * math.sin(phase)

    def add_pop(t0: float, f0: float = 380.0, f1: float = 820.0, dur: float = 0.08, amp: float = 0.14):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.sin(math.pi * p) * (1.0 - 0.35 * p)
                freq = f0 + (f1 - f0) * p
                buf[idx] += amp * env * math.sin(2.0 * math.pi * freq * (k / sr))

    def add_chime(t0: float, dur: float = 0.26, amp: float = 0.12):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.exp(-5.0 * p)
                t = k / sr
                buf[idx] += amp * env * (
                    0.6 * math.sin(2.0 * math.pi * 880.0 * t)
                    + 0.4 * math.sin(2.0 * math.pi * 1318.5 * t)
                )

    problem_kw = ("ama", "ancak", "sorun", "kop", "tehlike", "çök", "yok", "bozul", "hata")
    solution_kw = ("çözüm", "kilit", "koru", "kurtar", "güven", "durdur", "denge")

    for idx, b in enumerate(beats):
        t = float(b["start"])
        low = b["text"].lower()
        if idx > 0:
            add_whoosh(max(0.0, t - 0.06))
        if any(k in low for k in problem_kw):
            add_pop(t + 0.16, f0=280.0, f1=150.0, dur=0.14, amp=0.15)
        elif any(k in low for k in solution_kw):
            add_chime(t + 0.22)
        else:
            add_pop(t + 0.16)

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
        "[0:a]volume=1.0[a0];[1:a]volume=0.80[a1];[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[aout]",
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


def render_studio(project_dir: Path, out_mp4: Path) -> None:
    script_path = project_dir / "script.json"
    lines_path = project_dir / "data" / "lines.json"
    words_path = project_dir / "data" / "words.json"
    base_audio = project_dir / "data" / "mix.wav"
    if not base_audio.exists():
        base_audio = project_dir / "data" / "narration.wav"
    if not base_audio.exists():
        raise FileNotFoundError(f"No narration audio found in {project_dir / 'data'}")

    script = json.loads(script_path.read_text(encoding="utf-8")) if script_path.exists() else {}
    lines_data = json.loads(lines_path.read_text(encoding="utf-8")) if lines_path.exists() else {}
    words_data = json.loads(words_path.read_text(encoding="utf-8")) if words_path.exists() else []

    title = str(script.get("title") or project_dir.name)
    visual_theme = str(script.get("visual_theme") or "engineering").strip().lower()
    total_dur = ffprobe_duration(base_audio)
    total_frames = max(60, int(math.ceil(total_dur * FPS)))
    subtitles = build_subtitle_groups(words_data, total_dur)
    beats = format_narration_timeline(lines_data, words_data, total_dur, total_frames)
    print(f"[studio] Loaded {len(beats)} contiguous beats and {len(subtitles)} subtitle groups ({total_dur:.2f}s)", flush=True)

    remotion_dir = ROOT / "remotion"
    ok_gen = generate_episode_tsx(title, visual_theme, beats, total_frames, remotion_dir)
    if not ok_gen:
        raise RuntimeError("Failed to generate valid StudioKit EpisodeScene.tsx")

    work_dir = project_dir / "studio_2d"
    work_dir.mkdir(parents=True, exist_ok=True)
    audio_final = synthesize_event_sfx(beats, total_dur, base_audio, work_dir / "audio_final.wav")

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
    print(f"[studio] Rendering StudioKit EpisodeVideo ({total_frames} frames @ {FPS}fps)...", flush=True)
    proc = subprocess.run(cmd, cwd=str(remotion_dir))
    if proc.returncode != 0 or not raw_video.exists():
        raise RuntimeError(f"Remotion render failed (exit {proc.returncode})")

    verify_video_visual_quality(raw_video, total_dur)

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
    print(f"[studio] Rendered {out_mp4} ({out_mp4.stat().st_size / (1024 * 1024):.1f} MB)", flush=True)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: render_ai_story.py <project_dir> <out_mp4>", file=sys.stderr)
        return 2
    render_studio(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
