"""v7: Bespoke Per-Episode AI-Coded Remotion Animator (1080x1920 @ 30fps).
Instead of reusing static templates or generic stickers, Gemini writes a custom,
mechanism-accurate 2D cel-shaded Remotion TSX composition (remotion/src/EpisodeScene.tsx)
synced frame-by-frame to the Turkish narration timestamps, using @remotion/paths,
@remotion/shapes, @remotion/noise, spring(), and interpolate(). Automatically validates
TypeScript via `npx tsc --noEmit` with self-healing repair rounds before rendering.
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

USER_AGENT = "youtube-shorts-bot/7.0"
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
                "maxOutputTokens": 12000,
            },
        }
    ).encode("utf-8")

    for model in GEMINI_MODELS:
        try:
            conn = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=90)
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
                print(f"[v7] Gemini {model} HTTP {resp.status}", flush=True)
                continue
            data = json.loads(body)
            txt = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return txt
        except Exception as exc:
            print(f"[v7] Gemini {model} failed: {exc}", flush=True)
    return None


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
    for md in sorted(skill_dir.rglob("*.md"))[:6]:
        try:
            txt = md.read_text(encoding="utf-8", errors="ignore")[:1200]
            if txt:
                snippets.append(f"### {md.name}\n{txt}")
        except Exception:
            pass
    return "\n\n".join(snippets)[:4500]


def generate_bespoke_episode_tsx(
    title: str,
    beats: list[dict],
    total_frames: int,
    remotion_dir: Path,
) -> bool:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY for v7 bespoke Remotion generation")

    timeline_str = "\n".join(
        f"- Beat {i + 1} (frames {b['startFrame']}..{b['endFrame']}, {b['start']}s..{b['end']}s): \"{b['text']}\""
        for i, b in enumerate(beats)
    )
    skill_context = load_remotion_skill_rules()

    base_prompt = f"""You are an elite 2D motion-graphics engineer (Kurzgesagt / Vox / 2D cel-shaded scientific explainer studio) writing a **BESPOKE, EPISODE-SPECIFIC** Remotion React TSX component.

EPISODE TITLE: {title}
VIDEO FORMAT: 1080x1920 vertical 9:16, {FPS} fps, total {total_frames} frames.
SAFE ZONE: Keep all primary illustrations and labels inside y = 110..1520 (bottom 380px is reserved for synced Turkish subtitles).

EXACT NARRATION TIMELINE (SYNC EVERY VISUAL ACTION TO THESE EXACT FRAMES):
{timeline_str}

MANDATORY ART & ANIMATION RULES:
1. Export a named React component: `export const EpisodeScene: React.FC = () => {{ ... }}`.
2. **NO GENERIC TEMPLATES OR REPETITIVE STICKERS!** Every beat MUST visually depict and ANIMATE the exact physical object, animal, machine, or scientific phenomenon the narrator is speaking about in that beat (e.g., if about an elevator cable snapping, draw a detailed cutaway shaft, 4 steel cables snapping with recoil physics, spinning centrifugal governor wheel with flyweights swinging out, wedge safety jaws clamping onto steel guide rails with sparks, and a compressing hydraulic piston at the bottom).
3. **2D Cel-Shaded Studio Aesthetic:**
   - Cohesive illustrated world (choose a rich, topic-matched background palette: e.g., warm cream blueprint `#F6F1E7` for engineering/animals or deep midnight `#0B132B` for space/physics).
   - Bold crisp `#141414` black ink outlines (`stroke="#141414"`, `strokeWidth={4}` to `6`, `strokeLinecap="round"`, `strokeLinejoin="round"`).
   - Multi-layer cel-shading (base fill + lighter highlight shape + darker shadow shape + soft ground/contact shadow).
   - Smooth spring physics (`spring({{ frame: localFrame, fps, config: {{ damping: 12, stiffness: 160 }} }})`) and eased `interpolate(..., {{ extrapolateLeft: "clamp", extrapolateRight: "clamp" }})` — NEVER CSS transitions or `Math.random()`.
4. **Rich Motion & Story-Synced Turkish Callouts:**
   - Use `<Sequence from={{startF}} durationInFrames={{durF}}>` (with 10-frame smooth opacity/scale crossfades between beats) OR a continuous animated stage where the camera smoothly zooms/pans between parts of the mechanism.
   - Use `evolvePath` from `@remotion/paths` for animated drawing of force vectors, trajectories, cables, or cutaway leader lines.
   - Use `noise2D` from `@remotion/noise` for organic vibration, wobble, or fluid motion.
   - Place crisp, short Turkish technical labels (`fontFamily: "'DejaVu Sans', sans-serif"`, bold, high-contrast pill with `#141414` border) pointing directly at the animated mechanism parts.
5. **Strict Imports Only:** You may ONLY import from:
   - `"react"`
   - `"remotion"` (`AbsoluteFill`, `Easing`, `Sequence`, `interpolate`, `spring`, `useCurrentFrame`, `useVideoConfig`)
   - `"@remotion/paths"` (`evolvePath`)
   - `"@remotion/noise"` (`noise2D`)
   - `"@remotion/shapes"` (`makeCircle`, `makeRect`, `makePolygon`, `makeStar`, `makeTriangle`)
   Do NOT import any external URLs, images, CSS files, or unlisted packages.
6. Return ONLY the complete, valid TypeScript/TSX code inside a single ```tsx code fence. No explanation text.

{skill_context}
"""

    target_file = remotion_dir / "src" / "EpisodeScene.tsx"
    prompt = base_prompt

    for attempt in range(3):
        print(f"[v7] Generating bespoke EpisodeScene.tsx (attempt {attempt + 1}/3)...", flush=True)
        raw = call_gemini_text(api_key, prompt, temperature=0.45 if attempt == 0 else 0.2)
        if not raw:
            continue
        code = extract_tsx_code(raw)
        if "export const EpisodeScene" not in code:
            print("[v7] Generated code missing EpisodeScene export; retrying...", flush=True)
            continue

        target_file.write_text(code, encoding="utf-8")
        tsc = subprocess.run(
            ["npx", "tsc", "--noEmit"],
            cwd=str(remotion_dir),
            capture_output=True,
            text=True,
        )
        if tsc.returncode == 0:
            print(f"[v7] EpisodeScene.tsx compiled cleanly ({len(code)} chars)!", flush=True)
            return True

        err_msg = (tsc.stdout + "\n" + tsc.stderr).strip()[-2000:]
        print(f"[v7] TypeScript errors on attempt {attempt + 1}:\n{err_msg}", flush=True)
        prompt = f"""Fix ALL TypeScript errors in the following Remotion `EpisodeScene.tsx` file while keeping all rich bespoke animations intact.

TYPESCRIPT COMPILER ERRORS:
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

    def add_whoosh(t0: float, dur: float = 0.20, amp: float = 0.09):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        phase = 0.0
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.sin(math.pi * p) ** 2
                freq = 170.0 + 380.0 * math.sin(math.pi * p)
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
                freq = 360.0 + 420.0 * p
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


def render_v7(project_dir: Path, out_mp4: Path) -> None:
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
    ok_gen = generate_bespoke_episode_tsx(title, beats, total_frames, remotion_dir)
    if not ok_gen:
        raise RuntimeError("Failed to generate valid bespoke EpisodeScene.tsx after 3 attempts")

    work_dir = project_dir / "v7_remotion"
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
    print(f"[v7] Rendering bespoke EpisodeVideo ({total_frames} frames @ {FPS}fps)...", flush=True)
    proc = subprocess.run(cmd, cwd=str(remotion_dir))
    if proc.returncode != 0 or not raw_video.exists():
        raise RuntimeError(f"Remotion v7 render failed (exit {proc.returncode})")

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
    print(f"[v7] Rendered {out_mp4} ({out_mp4.stat().st_size / (1024 * 1024):.1f} MB)", flush=True)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: render_ai_story.py <project_dir> <out_mp4>", file=sys.stderr)
        return 2
    render_v7(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
