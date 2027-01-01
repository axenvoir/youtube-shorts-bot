#!/usr/bin/env python3
"""Render a 1-to-1 scene-matched 3D animated YouTube Short (1080x1920, 30fps):
1. Gemini 2.5 Flash writes 8 bespoke English 3D animation prompts matched 1-to-1 to the 8 Turkish lines.
2. Cloudflare Workers AI (@cf/black-forest-labs/flux-1-schnell) generates all 8 vertical 3D scenes for $0.
3. FFmpeg applies smooth Ken Burns camera motion (zoom/pan), xfade transitions, progress bar, ASS Turkish captions, and studio audio mix.

Usage:
  python3 scripts/render_ai_story.py <project_dir> <out_mp4>
"""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/1.0 (+https://github.com/axenvoir/youtube-shorts-bot)"

STYLE_ANCHOR = (
    "3D Pixar and Blender Cycles cinematic science animation style, rich dramatic volumetric lighting, "
    "ultra detailed textures, vivid deep contrast, vertical 9:16 composition, no text, no letters, no watermark, no logos"
)


def generate_scene_prompts_via_gemini(script: dict) -> list[str]:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    lines = [str(l.get("text", "")).strip() for l in script.get("lines", [])]
    title = str(script.get("title", "")).strip()
    theme = str(script.get("visual_theme", "space")).strip()
    hint = str(script.get("visual_hint", title)).strip()

    if api_key:
        model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        numbered = "\n".join(f"{i+1}. {txt}" for i, txt in enumerate(lines))
        prompt = (
            f"You are an elite 3D science documentary storyboard director (like Zack D. Films / Kurzgesagt 3D).\n"
            f"Episode title: {title} (theme: {theme}, visual context: {hint})\n\n"
            f"Write EXACTLY {len(lines)} vivid, concrete English image-generation prompts—one for each Turkish narration line below—so that EVERY image directly and literally illustrates what is being said in that exact sentence.\n\n"
            f"Turkish narration lines:\n{numbered}\n\n"
            f"STRICT RULES:\n"
            f"- Return ONLY a valid JSON object: {{\"prompts\": [\"prompt 1\", \"prompt 2\", ...]}} with exactly {len(lines)} strings.\n"
            f"- Keep a consistent 3D cinematic science animation look across all {len(lines)} shots.\n"
            f"- Each prompt must be 20-40 words describing the concrete subject, action, camera angle, and lighting.\n"
            f"- NEVER ask for text, numbers, labels, or words inside the image.\n"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.6, "responseMimeType": "application/json"},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            parts = res.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            raw_text = "".join(p.get("text", "") for p in parts).strip()
            if raw_text.startswith("```"):
                raw_text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)
            parsed = json.loads(raw_text)
            prompts = parsed.get("prompts", [])
            if isinstance(prompts, list) and len(prompts) == len(lines):
                print(f"[render_ai_story] Gemini generated {len(prompts)} 1-to-1 scene prompts.", flush=True)
                return [f"{str(p).strip()}, {STYLE_ANCHOR}" for p in prompts]
        except Exception as exc:
            print(f"[render_ai_story] Gemini storyboard fallback ({exc})", file=sys.stderr, flush=True)

    # Clean deterministic fallback if Gemini text fails
    angles = [
        "dramatic wide establishing shot",
        "intense close-up action shot",
        "scientific cutaway cross-section view",
        "dramatic low-angle perspective",
        "surprising twist reveal moment with glowing highlights",
        "macro detail view showing physical forces",
        "epic climax wide cinematic view",
        "calm awe-inspiring final reveal shot",
    ]
    return [f"{hint}, {angles[i % len(angles)]}, {STYLE_ANCHOR}" for i in range(len(lines))]


def call_cloudflare_flux(account_id: str, api_token: str, prompt: str, dest: Path) -> bool:
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id.strip()}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    headers = {
        "Authorization": f"Bearer {api_token.strip()}",
        "Content-Type": "application/json",
        "User-Agent": USER_AGENT,
    }
    # Try vertical 768x1344 (9:16, divisible by 8) first; fall back to default square if dimensions rejected
    payloads = [
        {"prompt": prompt[:1800], "steps": 6, "width": 768, "height": 1344},
        {"prompt": prompt[:1800], "steps": 6},
    ]
    for payload in payloads:
        for attempt in range(1, 3):
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                b64_img = (res.get("result") or {}).get("image") or res.get("image") or ""
                if not b64_img:
                    raise RuntimeError(f"Empty image in Cloudflare response: {str(res)[:200]}")
                img_bytes = base64.b64decode(b64_img)
                if len(img_bytes) < 5000:
                    raise RuntimeError("Decoded image too small")
                dest.write_bytes(img_bytes)
                return True
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:250]
                print(f"[render_ai_story] Cloudflare HTTP {exc.code} (attempt {attempt}): {err_body}", file=sys.stderr, flush=True)
                if exc.code == 400 and "width" in payload:
                    break  # immediately try default payload without width/height
                time.sleep(1.5 * attempt)
            except Exception as exc:
                print(f"[render_ai_story] Cloudflare error (attempt {attempt}): {exc}", file=sys.stderr, flush=True)
                time.sleep(1.5 * attempt)
    return False


def norm_tr(w: str) -> str:
    return re.sub(r"[^\w]+", "", w.replace("İ", "i").casefold(), flags=re.UNICODE)


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass_subtitles(script: dict, lines_data: dict, words_data: list[dict], out_ass: Path) -> None:
    dur = float(lines_data["duration"])
    lines_meta = lines_data["lines"]

    events: list[tuple[float, float, str]] = []
    for i, ln in enumerate(script["lines"]):
        chunks = [c.strip() for c in str(ln.get("caps", ln["text"])).split("|") if c.strip()]
        ws = [w for w in words_data if w["line"] == i]
        if not ws or not chunks:
            continue
        counts = [len(c.split()) for c in chunks]
        total_c = sum(counts) or 1
        acc = 0
        from_idx = 0
        for j, chunk in enumerate(chunks):
            first = norm_tr(chunk.split()[0].lstrip("*"))
            idx = 0 if j == 0 else -1
            if j > 0:
                for k in range(from_idx + 1, len(ws)):
                    nw = norm_tr(ws[k]["w"])
                    if first and (nw == first or (len(first) > 2 and nw.startswith(first))):
                        idx = k
                        break
            if idx < 0:
                idx = max(from_idx + (1 if j else 0), min(len(ws) - 1, round(acc * len(ws) / total_c)))
            acc += counts[j]
            from_idx = idx
            start_t = max(0.0, float(ws[idx]["s"]) - 0.04)

            styled_words = []
            for tok in chunk.split():
                hi = tok.startswith("*")
                clean = tok.lstrip("*").replace("{", "").replace("}", "")
                clean = clean.replace("i", "İ").replace("ı", "I").upper()
                if hi:
                    styled_words.append(r"{\c&H004DD8FF&}" + clean + r"{\c&H00FFFFFF&}")
                else:
                    styled_words.append(clean)
            text_ass = r"{\fscx86\fscy86\t(0,95,\fscx100\fscy100)}" + " ".join(styled_words)
            events.append((start_t, float(lines_meta[i]["end"]), text_ass))

    final_events = []
    for k, (st, line_end, txt) in enumerate(events):
        if k + 1 < len(events):
            nxt_s = events[k + 1][0]
            et = min(nxt_s, line_end + 0.35) if nxt_s - line_end > 0.6 else nxt_s
        else:
            et = dur
        if et <= st + 0.08:
            et = st + 0.15
        final_events.append((st, et, txt))

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,84,&H00FFFFFF,&H004DD8FF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,8,4,2,65,65,430,1
Style: Hook,DejaVu Sans,52,&H00FFFFFF,&H00FFFFFF,&H00101010,&HB5101010,-1,0,0,0,100,100,0,0,3,14,0,8,70,70,155,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    title_badge = str(script.get("title", "")).strip().replace("{", "").replace("}", "")
    body_lines = []
    if title_badge:
        body_lines.append(
            f"Dialogue: 1,{fmt_ass_time(0.05)},{fmt_ass_time(min(3.2, dur))},Hook,,0,0,0,,{{\\fad(120,260)}}{title_badge}"
        )
    for st, et, txt in final_events:
        body_lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(et)},Default,,0,0,0,,{txt}")

    out_ass.write_text(header + "\n".join(body_lines) + "\n", encoding="utf-8")


def animate_image_to_clip(img_path: Path, out_mp4: Path, duration: float, motion_idx: int) -> None:
    """Turn a single bespoke 3D scene into a smooth 30fps animated 1080x1920 clip with Ken Burns motion."""
    fps = 30
    frames = max(15, int(round(duration * fps)))
    m = motion_idx % 4
    # Pre-scale high-res canvas (1440x2560) so zoompan has ultra-smooth subpixel motion without jitter
    if m == 0:
        # Smooth zoom-in toward center
        zp = f"zoompan=z='1.0+0.14*(on/{frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"
    elif m == 1:
        # Smooth zoom-out from 1.14 to 1.00
        zp = f"zoompan=z='1.14-0.14*(on/{frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"
    elif m == 2:
        # Gentle pan left -> right at 1.12x zoom
        zp = f"zoompan=z='1.12':x='(iw-iw/zoom)*(on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"
    else:
        # Gentle pan right -> left at 1.12x zoom
        zp = f"zoompan=z='1.12':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"

    vf = (
        "scale=1440:2560:force_original_aspect_ratio=increase,"
        "crop=1440:2560,"
        f"{zp},"
        "setsar=1,"
        "eq=contrast=1.06:saturation=1.10:brightness=-0.03,"
        "vignette=PI/4.8"
    )
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-loop", "1", "-i", str(img_path),
            "-vf", vf,
            "-t", f"{duration:.3f}",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        check=True,
    )


def render_ai_story(proj_dir: Path, out_mp4: Path, scenes_override: list[Path] | None = None) -> None:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if scenes_override is None and (not account_id or not api_token):
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN not configured")

    script = json.loads((proj_dir / "script.json").read_text(encoding="utf-8"))
    lines_data = json.loads((proj_dir / "data/lines.json").read_text(encoding="utf-8"))
    words_data = json.loads((proj_dir / "data/words.json").read_text(encoding="utf-8"))
    audio_wav = proj_dir / "data/mix.wav"
    if not audio_wav.is_file():
        audio_wav = proj_dir / "data/narration.wav"

    dur = float(lines_data["duration"])
    lines_meta = lines_data["lines"]
    n_shots = len(lines_meta)

    if scenes_override is not None:
        scene_imgs = scenes_override
    else:
        prompts = generate_scene_prompts_via_gemini(script)
        scenes_dir = proj_dir / "assets/ai_scenes"
        scenes_dir.mkdir(parents=True, exist_ok=True)
        scene_imgs = []
        for idx, ptxt in enumerate(prompts):
            img_path = scenes_dir / f"scene_{idx:02d}.jpg"
            ok = call_cloudflare_flux(account_id, api_token, ptxt, img_path)
            if ok:
                scene_imgs.append(img_path)
                print(f"[render_ai_story] Generated 3D scene {idx+1}/{len(prompts)}: {img_path.name} ({img_path.stat().st_size//1024} KB)", flush=True)
            else:
                scene_imgs.append(None)

        valid_imgs = [im for im in scene_imgs if im is not None]
        if len(valid_imgs) < 4:
            raise RuntimeError(f"Too few AI scenes generated ({len(valid_imgs)}/{n_shots})")
        # Fill any rare failed scene with nearest valid neighbor
        scene_imgs = [im if im is not None else valid_imgs[i % len(valid_imgs)] for i, im in enumerate(scene_imgs)]

    # Exact segment durations with xfade overlap compensation
    xfade_d = 0.22
    starts = [0.0] + [max(0.1, float(lines_meta[i]["start"]) - 0.08) for i in range(1, n_shots)]
    raw_durs = []
    for i in range(n_shots):
        end_t = starts[i + 1] if i + 1 < n_shots else dur
        raw_durs.append(max(0.7, end_t - starts[i]))

    segs_dir = proj_dir / "assets/ai_segs"
    segs_dir.mkdir(parents=True, exist_ok=True)
    seg_files: list[Path] = []
    clip_durs: list[float] = []
    for i, rd in enumerate(raw_durs):
        # Add xfade_d to every clip except the last so total output duration equals sum(raw_durs) == dur
        cd = rd + (xfade_d if i < n_shots - 1 else 0.0)
        seg_out = segs_dir / f"seg_{i:02d}.mp4"
        animate_image_to_clip(scene_imgs[i], seg_out, cd, i)
        seg_files.append(seg_out)
        clip_durs.append(cd)

    ass_file = proj_dir / "assets/captions.ass"
    build_ass_subtitles(script, lines_data, words_data, ass_file)
    ass_escaped = str(ass_file.resolve()).replace("\\", "/").replace(":", "\\:")

    # Build FFmpeg xfade chain across all N animated clips + progress bar + ASS captions
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for sf in seg_files:
        cmd += ["-i", str(sf)]
    cmd += ["-i", str(audio_wav)]
    audio_idx = len(seg_files)

    transitions = ["fade", "wipeleft", "fade", "smoothleft", "fade", "wiperight", "fade"]
    fc_parts = []
    if len(seg_files) == 1:
        last_v = "[0:v]"
    else:
        offset = clip_durs[0] - xfade_d
        fc_parts.append(f"[0:v][1:v]xfade=transition={transitions[0]}:duration={xfade_d:.2f}:offset={offset:.3f}[v1]")
        for i in range(2, len(seg_files)):
            offset += clip_durs[i - 1] - xfade_d
            tr = transitions[(i - 1) % len(transitions)]
            fc_parts.append(f"[v{i-1}][{i}:v]xfade=transition={tr}:duration={xfade_d:.2f}:offset={offset:.3f}[v{i}]")
        last_v = f"[v{len(seg_files)-1}]"

    fc_parts.append(
        f"{last_v}"
        f"drawbox=x=54:y=72:w=972:h=10:color=white@0.22:t=fill,"
        f"drawbox=x=54:y=72:w='max(12,972*min(1,t/{dur:.3f}))':h=10:color=0xFFD84D@0.95:t=fill,"
        f"ass='{ass_escaped}'[vout]"
    )

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd += [
        "-filter_complex", ";".join(fc_parts),
        "-map", "[vout]",
        "-map", f"{audio_idx}:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    if not out_mp4.is_file() or out_mp4.stat().st_size < 100_000:
        raise RuntimeError("AI Story MP4 render output missing or too small")
    print(f"[render_ai_story] RENDER_OK {out_mp4} ({out_mp4.stat().st_size // 1024} KB, {n_shots} bespoke 3D AI scenes)", flush=True)


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: render_ai_story.py <project_dir> <out_mp4>", file=sys.stderr)
        return 1
    render_ai_story(Path(sys.argv[1]), Path(sys.argv[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
