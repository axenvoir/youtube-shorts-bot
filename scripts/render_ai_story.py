#!/usr/bin/env python3
from __future__ import annotations
import base64, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/2.0"
STYLE_ANCHOR = (
    "3D Pixar and Unreal Engine 5 cinematic science animation, dramatic volumetric lighting, "
    "rich textures, vibrant high contrast, main subject centered cleanly in the middle vertical third "
    "for 9:16 framing, no text, no letters, no numbers, no watermark, no logos"
)
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3-flash-preview", "gemini-2.5-flash-lite"]

def tr_upper(text: str) -> str:
    return text.replace("i", "İ").replace("ı", "I").upper()

def escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")

def generate_storyboard_via_gemini(script: dict, beats_per_line: int = 2) -> list[dict]:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    lines = [str(l.get("text", "")).strip() for l in script.get("lines", [])]
    title = str(script.get("title", "")).strip()
    theme = str(script.get("visual_theme", "space")).strip()
    hint = str(script.get("visual_hint", title)).strip()
    total_scenes = len(lines) * beats_per_line

    if api_key and lines:
        numbered = "\n".join(f"{i+1}. {txt}" for i, txt in enumerate(lines))
        prompt = (
            f"You are an elite viral 3D science YouTube Shorts storyboard director (like Zack D. Films / Kurzgesagt 3D).\n"
            f"Episode title: {title}\nTheme: {theme}\nVisual context: {hint}\n\n"
            f"Create EXACTLY {total_scenes} sequential English 3D animation prompts — {beats_per_line} distinct visual beats "
            f"for EACH of the {len(lines)} Turkish narration lines below (Beat A = first half of sentence, Beat B = second half/climax).\n\n"
            f"Turkish narration lines:\n{numbered}\n\n"
            f"RULES:\n"
            f"1. Keep strict visual continuity (same hero subject/object across shots) like ONE continuous 3D animated film.\n"
            f"2. Every prompt MUST literally depict the exact physical event or object described in that Turkish sentence.\n"
            f"3. Vary camera angles between Beat A and Beat B (wide -> macro cutaway, POV plunge -> low angle).\n"
            f"4. Keep main subject centered in middle vertical third for 9:16 vertical video.\n"
            f"5. 22-40 English words per prompt. NEVER request text, labels, or numbers inside the image.\n"
            f"6. Return ONLY JSON: {{\"scenes\": [{{\"line\": 0, \"beat\": 0, \"prompt\": \"...\"}}]}} with EXACTLY {total_scenes} items."
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.65, "responseMimeType": "application/json"}}
        models = [m for m in [os.environ.get("GEMINI_MODEL", "").strip(), *GEMINI_MODELS] if m]
        for model in dict.fromkeys(models):
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json", "User-Agent": USER_AGENT}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=50) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                raw = "".join(p.get("text", "") for p in res.get("candidates", [{}])[0].get("content", {}).get("parts", [])).strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", raw)
                    raw = re.sub(r"\s*```$", "", raw)
                scenes = json.loads(raw).get("scenes", [])
                if isinstance(scenes, list) and len(scenes) == total_scenes:
                    out = []
                    for idx, sc in enumerate(scenes):
                        pt = str(sc.get("prompt", "") if isinstance(sc, dict) else sc).strip() or f"{hint}, 3D science scene {idx+1}"
                        out.append({"line": idx // beats_per_line, "beat": idx % beats_per_line, "prompt": f"{pt}, {STYLE_ANCHOR}"})
                    print(f"[render_ai_story] Gemini ({model}) generated {len(out)} 1-to-1 scenes.", flush=True)
                    return out
            except Exception as exc:
                print(f"[render_ai_story] Gemini {model} failed ({exc}), trying next...", file=sys.stderr, flush=True)

    angles = ["dramatic wide establishing shot", "intense close-up action shot", "3D scientific cutaway cross-section", "dramatic low-angle hero view", "extreme macro physical detail", "dramatic POV motion shot", "glowing climax cinematic reveal", "awe-inspiring final shot"]
    return [{"line": i, "beat": b, "prompt": f"{hint}, depicting {txt[:80]}, {angles[(i*beats_per_line+b)%len(angles)]}, {STYLE_ANCHOR}"} for i, txt in enumerate(lines) for b in range(beats_per_line)]

def call_cloudflare_flux(account_id: str, api_token: str, prompt: str, dest: Path) -> bool:
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id.strip()}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    headers = {"Authorization": f"Bearer {api_token.strip()}", "Content-Type": "application/json", "User-Agent": USER_AGENT}
    payload = {"prompt": prompt[:1800], "steps": 4}
    for attempt in range(1, 4):
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                res = json.loads(resp.read().decode("utf-8"))
            b64 = (res.get("result") or {}).get("image") or res.get("image") or ""
            img = base64.b64decode(b64) if b64 else b""
            if len(img) < 5000:
                raise RuntimeError("Empty or small image")
            dest.write_bytes(img)
            return True
        except Exception as exc:
            print(f"[render_ai_story] Cloudflare attempt {attempt} error: {exc}", file=sys.stderr, flush=True)
            time.sleep(2.0 * attempt)
    return False

def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    return f"{int(sec//3600)}:{int((sec%3600)//60):02d}:{sec%60.0:05.2f}"

def build_hormozi_ass_subtitles(script: dict, lines_data: dict, words_data: list[dict], out_ass: Path) -> None:
    dur = float(lines_data["duration"])
    title = tr_upper(str(script.get("title", "")).strip())
    valid = [{"word": str(w.get("word", "")).strip(), "start": float(w.get("start", 0.0)), "end": float(w.get("end", 0.0))} for w in words_data if str(w.get("word", "")).strip()]
    groups, cur, cur_chars = [], [], 0
    for w in valid:
        wl = len(w["word"])
        gap = (w["start"] - cur[-1]["end"]) if cur else 0.0
        if cur and (len(cur) >= 3 or cur_chars + 1 + wl > 17 or gap > 0.45):
            groups.append(cur); cur = [w]; cur_chars = wl
        else:
            cur.append(w); cur_chars = wl if len(cur) == 1 else cur_chars + 1 + wl
    if cur:
        groups.append(cur)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Viral,DejaVu Sans,84,&H00FFFFFF,&H0000FFFF,&H00000000,&HB0000000,-1,0,0,0,100,100,1,0,1,8,5,2,55,55,440,1
Style: HookTitle,DejaVu Sans,54,&H0000EAFF,&H00FFFFFF,&H00000000,&HC0000000,-1,0,0,0,100,100,1,0,3,14,0,8,70,70,130,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    evs = []
    if title:
        evs.append(f"Dialogue: 2,{fmt_ass_time(0.0)},{fmt_ass_time(min(2.6, dur))},HookTitle,,0,0,0,,{{\\fad(120,260)}}{escape_ass(title)}")
    hi_cols = ["&H0000EAFF&", "&H0055FF33&"]
    for g_idx, grp in enumerate(groups):
        g_end = grp[-1]["end"]
        if g_idx + 1 < len(groups) and 0 < groups[g_idx + 1][0]["start"] - g_end < 0.25:
            g_end = groups[g_idx + 1][0]["start"]
        g_end = min(dur, max(g_end, grp[0]["start"] + 0.2))
        hi = hi_cols[g_idx % 2]
        for w_idx, w in enumerate(grp):
            es = w["start"]
            ee = max(es + 0.06, grp[w_idx + 1]["start"]) if w_idx + 1 < len(grp) else max(es + 0.08, g_end)
            parts = []
            for j, it in enumerate(grp):
                wt = escape_ass(tr_upper(it["word"]))
                parts.append(f"{{\\t(0,55,\\fscx118\\fscy118)\\t(55,120,\\fscx100\\fscy100)\\c{hi}}}{wt}{{\\r}}" if j == w_idx else wt)
            evs.append(f"Dialogue: 1,{fmt_ass_time(es)},{fmt_ass_time(ee)},Viral,,0,0,0,,{' '.join(parts)}")
    out_ass.write_text(header + "\n".join(evs) + "\n", encoding="utf-8")

def synthesize_cut_sfx_audio(base_audio: Path, cut_times: list[float], total_dur: float, out_audio: Path) -> Path:
    cuts = [t for t in cut_times if 0.6 < t < total_dur - 0.5][:14]
    if not cuts:
        return base_audio
    whoosh = out_audio.parent / "_whoosh.wav"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "anoisesrc=color=pink:duration=0.28:amplitude=0.14", "-af", "bandpass=f=650:w=500,afade=t=in:st=0:d=0.07,afade=t=out:st=0.12:d=0.16,volume=0.38", "-ar", "48000", "-ac", "2", str(whoosh)], check=True)
    inputs = ["-i", str(base_audio)]
    f_parts = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo[base]"]
    labels = ["[base]"]
    for idx, ct in enumerate(cuts):
        inputs.extend(["-i", str(whoosh)])
        ms = max(0, int((ct - 0.10) * 1000))
        f_parts.append(f"[{idx+1}:a]adelay={ms}|{ms}[w{idx}]")
        labels.append(f"[w{idx}]")
    f_parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95[aout]")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(f_parts), "-map", "[aout]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(out_audio)], check=True)
    return out_audio

def render_ai_story(project_dir: Path, out_mp4: Path) -> None:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN are required")
    script = json.loads((project_dir / "script.json").read_text(encoding="utf-8"))
    lines_data = json.loads((project_dir / "data" / "lines.json").read_text(encoding="utf-8"))
    words_data = json.loads((project_dir / "data" / "words.json").read_text(encoding="utf-8"))
    mix_wav = project_dir / "data" / "mix.wav"
    if not mix_wav.exists():
        mix_wav = project_dir / "data" / "narration.wav"
    total_dur = float(lines_data["duration"])
    lines_meta = lines_data["lines"]
    beats_per_line = 2
    storyboard = generate_storyboard_via_gemini(script, beats_per_line=beats_per_line)

    scenes_dir = project_dir / "ai_scenes_v2"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    scene_paths: list[Path] = []
    for idx, sc in enumerate(storyboard):
        dest = scenes_dir / f"scene_{idx:02d}.jpg"
        if dest.exists() and dest.stat().st_size > 5000:
            scene_paths.append(dest); continue
        if call_cloudflare_flux(account_id, api_token, sc["prompt"], dest):
            print(f"[render_ai_story] Generated 3D scene {idx+1}/{len(storyboard)}: {dest.name} ({dest.stat().st_size//1024} KB)", flush=True)
            scene_paths.append(dest)
        else:
            scene_paths.append(Path(""))
    valid = [p for p in scene_paths if p and p.exists()]
    if len(valid) < 4:
        raise RuntimeError(f"Too few Cloudflare scenes ({len(valid)}/{len(storyboard)})")
    for idx, p in enumerate(scene_paths):
        if not p or not p.exists():
            scene_paths[idx] = valid[idx % len(valid)]

    beat_durs, cut_times, cursor = [], [], 0.0
    for i, lm in enumerate(lines_meta):
        s0 = float(lm["start"]) if i > 0 else 0.0
        s1 = float(lines_meta[i + 1]["start"]) if i + 1 < len(lines_meta) else total_dur
        half = max(1.6, s1 - s0) / beats_per_line
        for b in range(beats_per_line):
            d = max(0.9, half); beat_durs.append(d); cursor += d
            if not (i == len(lines_meta) - 1 and b == beats_per_line - 1):
                cut_times.append(cursor)

    ass_path = scenes_dir / "captions_viral.ass"
    build_hormozi_ass_subtitles(script, lines_data, words_data, ass_path)
    try:
        final_audio = synthesize_cut_sfx_audio(mix_wav, cut_times, total_dur, scenes_dir / "mix_with_sfx.wav")
    except Exception:
        final_audio = mix_wav

    fps, xfade_d, clip_paths = 30, 0.22, []
    presets = [
        ("min(zoom+0.0022,1.22)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
        ("if(eq(on,1),1.22,max(zoom-0.0022,1.0))", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
        ("min(zoom+0.0018,1.18)", "max(0,min(iw-iw/zoom,(iw-iw/zoom)*on/max(1,duration)))", "ih/2-(ih/zoom/2)"),
        ("min(zoom+0.0018,1.18)", "max(0,min(iw-iw/zoom,(iw-iw/zoom)*(1-on/max(1,duration))))", "ih/2-(ih/zoom/2)"),
        ("min(zoom+0.0018,1.18)", "iw/2-(iw/zoom/2)", "max(0,min(ih-ih/zoom,(ih-ih/zoom)*(1-on/max(1,duration))))"),
        ("min(zoom+0.0018,1.18)", "iw/2-(iw/zoom/2)", "max(0,min(ih-ih/zoom,(ih-ih/zoom)*on/max(1,duration)))"),
    ]
    for idx, (img_path, dur) in enumerate(zip(scene_paths, beat_durs)):
        cd = dur + (xfade_d if idx < len(scene_paths) - 1 else 0.15)
        frames = max(24, int(round(cd * fps)))
        ze, xe, ye = presets[idx % len(presets)]
        xe, ye = xe.replace("duration", str(frames)), ye.replace("duration", str(frames))
        co = scenes_dir / f"clip_{idx:02d}.mp4"
        vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='{ze}':x='{xe}':y='{ye}':d={frames}:s=1080x1920:fps={fps},eq=contrast=1.08:saturation=1.18:brightness=0.01,vignette=PI/4.8,format=yuv420p"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-loop", "1", "-i", str(img_path), "-t", f"{cd:.3f}", "-vf", vf, "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", str(co)], check=True)
        clip_paths.append(co)

    transitions = ["zoomin", "smoothleft", "fadeblack", "smoothright", "wipeup", "radial", "smoothup", "fade"]
    inputs = [a for cp in clip_paths for a in ("-i", str(cp))] + ["-i", str(final_audio)]
    f_parts, prev, offset = [], "[0:v]", 0.0
    for i in range(1, len(clip_paths)):
        offset += beat_durs[i - 1]
        tr = transitions[(i - 1) % len(transitions)]
        f_parts.append(f"{prev}[{i}:v]xfade=transition={tr}:duration={xfade_d:.3f}:offset={max(0.0, offset - xfade_d):.3f}[v{i}]")
        prev = f"[v{i}]"
    ass_esc = str(ass_path).replace("\\", "/").replace(":", "\\:")
    f_parts.append(f"{prev}drawbox=x=0:y=0:w='iw*min(1,t/{total_dur:.3f})':h=12:color=#FFE600@0.95:t=fill,ass='{ass_esc}',format=yuv420p[vout]")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(f_parts), "-map", "[vout]", "-map", f"{len(clip_paths)}:a", "-t", f"{total_dur+0.15:.3f}", "-r", str(fps), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out_mp4)], check=True)
    print(f"RENDER_OK {out_mp4} ({out_mp4.stat().st_size//1024} KB, {len(clip_paths)} 1-to-1 AI 3D scenes, Hormozi captions + SFX)", flush=True)

def main() -> int:
    if len(sys.argv) != 3:
        return 2
    render_ai_story(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
