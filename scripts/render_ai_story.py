"""v6: Remotion Studio Motion-Graphics + 2D Cel-Shaded Illustrated Engine (1080x1920 @ 30fps).
Combines bespoke 2D black-outlined cel-shaded cartoon illustrations (Cloudflare Flux, $0)
with Remotion React/SVG motion graphics (@remotion/transitions slide/wipe/fade, spring-physics
Turkish callout badges, animated SVG trim-path arrows, dial gauges, check/cross stamps,
>> time-skip pills, live particle FX, synced word-highlight Turkish subtitles, and 3-layer SFX).
"""

import base64
import http.client
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/6.0"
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


def call_gemini_json(api_key: str, prompt_text: str) -> dict | None:
    if not api_key:
        return None
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {
                "temperature": 0.7,
                "responseMimeType": "application/json",
            },
        }
    ).encode("utf-8")

    for model in GEMINI_MODELS:
        try:
            conn = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=45)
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
                print(f"[v6] Gemini {model} HTTP {resp.status}", flush=True)
                continue
            data = json.loads(body)
            txt = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            if txt.startswith("```"):
                txt = txt.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            return json.loads(txt)
        except Exception as exc:
            print(f"[v6] Gemini {model} failed: {exc}", flush=True)
    return None


def generate_production_plan(script: dict, lines_data, total_dur: float) -> list[dict]:
    title = str(script.get("title") or "Bilim Hikayesi")
    narration_parts = []
    if isinstance(lines_data, list):
        for ln in lines_data:
            if isinstance(ln, dict):
                t = ln.get("text") or ln.get("line") or ""
                if t:
                    narration_parts.append(str(t))
            elif isinstance(ln, str):
                narration_parts.append(ln)
    elif isinstance(script.get("lines"), list):
        for ln in script["lines"]:
            if isinstance(ln, dict) and ln.get("text"):
                narration_parts.append(str(ln["text"]))
            elif isinstance(ln, str):
                narration_parts.append(ln)

    full_script = " ".join(narration_parts)[:2200]
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    prompt = f"""You are a senior 2D animated explainer director (Kurzgesagt / 2D cel-shaded cartoon style) planning an 8-scene vertical 9:16 YouTube Short in Turkish.
Title: {title}
Duration: {total_dur:.1f} seconds
Narration: {full_script}

Return STRICT JSON with key "scenes": a list of exactly 8 objects covering 0 to {total_dur:.1f}s continuously.
Each scene object MUST have:
- "prompt": English visual prompt for a 2D cel-shaded cartoon illustration with bold crisp black ink outlines, clean vibrant flat shading, expressive clear focal subject, vertical 9:16 framing, NO text, NO letters, NO watermarks.
- "camera": one of ["zoom_in", "zoom_out", "pan_left", "pan_right", "dramatic_push"]
- "transition": one of ["slide_right", "wipe_left", "fade", "slide_up"]
- "shake": boolean (true only on 1-2 dramatic impact scenes)
- "fx": one of ["none", "sparks", "smoke", "bubbles", "heat_glow", "cold_frost", "speed_lines"]
- "badge": short punchy Turkish callout (1-3 words max, e.g. "35°C", "KRİTİK HATA", "ÇÖZÜM", or "" if none; use on 4-5 scenes)
- "badge_color": one of ["yellow", "red", "green", "blue", "white"]
- "badge_pos": one of ["top-right", "top-left", "mid-right", "mid-left"]
- "timeskip": short Turkish time-skip label (e.g. "8 DAKİKA SONRA", "3. GECE") on at most 1-2 scenes, otherwise ""
- "arrow": boolean (true on 2-3 scenes to highlight a mechanism)
- "check": boolean (true on 1-2 solution scenes)
- "cross": boolean (true on 1-2 problem scenes)
- "gauge_label": short Turkish metric name (e.g. "SICAKLIK", "BASINÇ") on 1-2 scenes, otherwise ""
- "gauge_value": integer 10 to 95
"""

    plan = call_gemini_json(api_key, prompt)
    scenes = plan.get("scenes") if isinstance(plan, dict) else None

    if not isinstance(scenes, list) or len(scenes) < 4:
        scenes = [
            {
                "prompt": f"2D cel-shaded cartoon illustration with bold black ink outlines, vibrant flat shading, dramatic science explainer scene about {title}, vertical 9:16 framing, no text, scene {i + 1}",
                "camera": ["zoom_in", "pan_left", "dramatic_push", "zoom_out"][i % 4],
                "transition": ["slide_right", "wipe_left", "fade", "slide_up"][i % 4],
                "shake": i in (2, 5),
                "fx": ["none", "sparks", "speed_lines", "heat_glow"][i % 4],
                "badge": "",
                "badge_color": "yellow",
                "badge_pos": "top-right",
                "timeskip": "",
                "arrow": i in (1, 4),
                "check": i == 7,
                "cross": i == 2,
                "gauge_label": "",
                "gauge_value": 75,
            }
            for i in range(8)
        ]

    scenes = scenes[:8]
    n = len(scenes)
    slot = total_dur / n
    normalized = []
    for idx, sc in enumerate(scenes):
        if not isinstance(sc, dict):
            sc = {}
        start = round(idx * slot, 3)
        end = round(total_dur if idx == n - 1 else (idx + 1) * slot, 3)
        raw_prompt = str(sc.get("prompt") or f"2D cel-shaded cartoon illustration about {title}, bold black ink outlines, no text").strip()
        if "no text" not in raw_prompt.lower():
            raw_prompt += ", bold black ink outlines, 2D cel-shaded cartoon illustration, vibrant colors, vertical 9:16 composition, no text, no letters"
        normalized.append(
            {
                "id": idx,
                "prompt": raw_prompt,
                "start": start,
                "end": end,
                "camera": str(sc.get("camera") or "zoom_in"),
                "transition": str(sc.get("transition") or "slide_right"),
                "shake": bool(sc.get("shake", False)),
                "fx": str(sc.get("fx") or "none"),
                "badge": str(sc.get("badge") or "")[:24],
                "badge_color": str(sc.get("badge_color") or "yellow"),
                "badge_pos": str(sc.get("badge_pos") or "top-right"),
                "timeskip": str(sc.get("timeskip") or "")[:22],
                "arrow": bool(sc.get("arrow", False)),
                "check": bool(sc.get("check", False)),
                "cross": bool(sc.get("cross", False)),
                "gauge_label": str(sc.get("gauge_label") or "")[:16],
                "gauge_value": int(sc.get("gauge_value", 70) or 70),
            }
        )
    return normalized


def call_cloudflare_flux(account_id: str, api_token: str, prompt: str, dest: Path) -> bool:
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
                print(f"[v6] Cloudflare Flux HTTP {resp.status} (try {attempt + 1})", flush=True)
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
            print(f"[v6] Cloudflare Flux error (try {attempt + 1}): {exc}", flush=True)
    return False


def synthesize_studio_sfx(scenes: list[dict], total_dur: float, base_audio: Path, out_wav: Path) -> Path:
    sr = 48000
    n_samples = int(math.ceil(total_dur * sr))
    buf = [0.0] * n_samples

    def add_pop(t0: float, freq0: float = 340.0, freq1: float = 760.0, dur: float = 0.09, amp: float = 0.16):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.sin(math.pi * p) * (1.0 - 0.35 * p)
                freq = freq0 + (freq1 - freq0) * p
                buf[idx] += amp * env * math.sin(2.0 * math.pi * freq * (k / sr))

    def add_whoosh(t0: float, dur: float = 0.22, amp: float = 0.10):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        phase = 0.0
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.sin(math.pi * p) ** 2
                freq = 160.0 + 420.0 * math.sin(math.pi * p)
                phase += 2.0 * math.pi * freq / sr
                buf[idx] += amp * env * math.sin(phase)

    def add_chime(t0: float, dur: float = 0.28, amp: float = 0.14):
        start_i = int(t0 * sr)
        length = int(dur * sr)
        for k in range(length):
            idx = start_i + k
            if 0 <= idx < n_samples:
                p = k / max(1, length)
                env = math.exp(-5.0 * p)
                t = k / sr
                val = 0.6 * math.sin(2.0 * math.pi * 880.0 * t) + 0.4 * math.sin(2.0 * math.pi * 1318.5 * t)
                buf[idx] += amp * env * val

    for idx, sc in enumerate(scenes):
        t = float(sc["start"])
        if idx > 0:
            add_whoosh(max(0.0, t - 0.08))
        if sc.get("badge"):
            add_pop(t + 0.20)
        if sc.get("check"):
            add_chime(t + 0.40)
        if sc.get("cross"):
            add_pop(t + 0.40, freq0=260.0, freq1=140.0, dur=0.16, amp=0.18)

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
        "[0:a]volume=1.0[a0];[1:a]volume=0.85[a1];[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[aout]",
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


def render_with_remotion(
    remotion_dir: Path,
    props: dict,
    audio_path: Path,
    out_mp4: Path,
) -> bool:
    props_file = remotion_dir / "render_props.json"
    raw_video = remotion_dir / "out_raw.mp4"
    props_file.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        "npx",
        "remotion",
        "render",
        "src/index.tsx",
        "ShortVideo",
        str(raw_video),
        f"--props={props_file}",
        "--codec=h264",
        "--crf=18",
        "--pixel-format=yuv420p",
        "--concurrency=2",
        "--muted",
        "--overwrite",
    ]
    print(f"[v6] Running Remotion render ({props['totalFrames']} frames @ {FPS}fps)...", flush=True)
    proc = subprocess.run(cmd, cwd=str(remotion_dir))
    if proc.returncode != 0 or not raw_video.exists():
        print(f"[v6] Remotion render failed with exit code {proc.returncode}", flush=True)
        return False

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    mux_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_video),
        "-i",
        str(audio_path),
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
    if mux.returncode != 0:
        print(f"[v6] FFmpeg mux failed: {mux.stderr[-400:]}", flush=True)
        return False
    return out_mp4.exists() and out_mp4.stat().st_size > 100000


def render_v6(project_dir: Path, out_mp4: Path) -> None:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise RuntimeError("Missing CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN")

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

    total_dur = ffprobe_duration(base_audio)
    total_frames = max(60, int(math.ceil(total_dur * FPS)))
    subtitles = build_subtitle_groups(words_data, total_dur)
    scenes = generate_production_plan(script, lines_data, total_dur)

    remotion_dir = ROOT / "remotion"
    scenes_public_dir = remotion_dir / "public" / "scenes"
    if scenes_public_dir.exists():
        shutil.rmtree(scenes_public_dir)
    scenes_public_dir.mkdir(parents=True, exist_ok=True)

    valid_scenes = []
    last_good_img = None
    for sc in scenes:
        fname = f"illus_{sc['id']:02d}.jpg"
        dest = scenes_public_dir / fname
        ok = call_cloudflare_flux(account_id, api_token, sc["prompt"], dest)
        if ok:
            last_good_img = dest
            sc["image"] = f"scenes/{fname}"
            valid_scenes.append(sc)
        elif last_good_img is not None:
            shutil.copy2(last_good_img, dest)
            sc["image"] = f"scenes/{fname}"
            valid_scenes.append(sc)

    if len(valid_scenes) < 3:
        raise RuntimeError(f"Only {len(valid_scenes)} illustrations generated; aborting v6")

    if len(valid_scenes) != len(scenes):
        slot = total_dur / len(valid_scenes)
        for idx, sc in enumerate(valid_scenes):
            sc["id"] = idx
            sc["start"] = round(idx * slot, 3)
            sc["end"] = round(total_dur if idx == len(valid_scenes) - 1 else (idx + 1) * slot, 3)

    work_dir = project_dir / "v6_remotion"
    work_dir.mkdir(parents=True, exist_ok=True)
    audio_final = synthesize_studio_sfx(valid_scenes, total_dur, base_audio, work_dir / "audio_final.wav")

    props = {
        "title": str(script.get("title") or ""),
        "fps": FPS,
        "totalFrames": total_frames,
        "scenes": valid_scenes,
        "subtitles": subtitles,
    }

    ok = render_with_remotion(remotion_dir, props, audio_final, out_mp4)
    if not ok:
        raise RuntimeError("Remotion render_v6 failed")
    print(f"[v6] Rendered {out_mp4} ({out_mp4.stat().st_size / (1024 * 1024):.1f} MB)", flush=True)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: render_ai_story.py <project_dir> <out_mp4>", file=sys.stderr)
        return 2
    render_v6(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
