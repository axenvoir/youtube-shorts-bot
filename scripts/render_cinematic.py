#!/usr/bin/env python3
"""Render a cinematic 1080x1920 30fps YouTube Short using real HD Pixabay video clips + FFmpeg + ASS subtitles.

Usage:
  python3 scripts/render_cinematic.py <project_dir> <out_mp4>
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/1.0 (+https://github.com/axenvoir/youtube-shorts-bot)"

# Theme-specific fallback Pixabay queries (always return rich HD clips)
THEME_QUERIES = {
    "space": ["space galaxy stars", "planet earth orbit", "nebula cosmos", "astronaut space", "solar system"],
    "animals": ["ocean underwater marine", "wildlife nature", "deep sea fish", "shark ocean", "forest nature"],
    "engineering": ["airplane sky clouds", "modern technology", "skyscraper city", "lightning storm", "rocket launch"],
}

STOPWORDS = {
    "3d", "cinematic", "render", "cutaway", "visualization", "glowing", "dramatic", "ultra",
    "sharp", "dark", "backdrop", "view", "macro", "technical", "showing", "with", "from",
    "into", "over", "under", "through", "around", "about", "like", "that", "this", "their",
    "the", "and", "for", "of", "in", "on", "to", "a", "an", "by", "as", "at", "its", "massive",
    "giant", "bright", "blue", "cyan", "golden", "amber", "orange", "white", "red",
}


def build_queries(script: dict) -> list[str]:
    theme = str(script.get("visual_theme", "space")).strip().lower()
    hint = str(script.get("visual_hint", "")).strip()
    tokens = [t.lower() for t in re.findall(r"[A-Za-z]+", hint) if len(t) >= 3 and t.lower() not in STOPWORDS]
    queries: list[str] = []
    if len(tokens) >= 2:
        queries.append(" ".join(tokens[:2]))
    if len(tokens) >= 4:
        queries.append(" ".join(tokens[2:4]))
    if len(tokens) >= 3:
        queries.append(f"{tokens[0]} {tokens[2]}")
    if tokens:
        queries.append(tokens[0])
    queries.extend(THEME_QUERIES.get(theme, THEME_QUERIES["space"]))
    # Deduplicate while preserving order
    seen = set()
    uniq = []
    for q in queries:
        if q not in seen:
            seen.add(q)
            uniq.append(q)
    return uniq[:8]


def fetch_pixabay_clips(api_key: str, queries: list[str], dest_dir: Path, needed: int = 8) -> list[Path]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    candidates: list[tuple[int, str]] = []
    seen_ids: set[int] = set()

    for q in queries:
        if len(candidates) >= needed + 4:
            break
        qs = urllib.parse.urlencode({
            "key": api_key.strip(),
            "q": q,
            "per_page": 12,
            "safesearch": "true",
        })
        url = f"https://pixabay.com/api/videos/?{qs}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"[render_cinematic] Pixabay query '{q}' failed: {exc}", file=sys.stderr, flush=True)
            continue

        for hit in data.get("hits", []):
            vid = int(hit.get("id", 0))
            if not vid or vid in seen_ids:
                continue
            vids = hit.get("videos") or {}
            # Prefer medium (720p/1080p) for fast reliable download + sharp quality, fallback large/small
            chosen = ""
            for tier in ("medium", "large", "small"):
                u = (vids.get(tier) or {}).get("url", "")
                if u:
                    chosen = u
                    break
            if chosen:
                seen_ids.add(vid)
                candidates.append((vid, chosen))

    downloaded: list[Path] = []
    for idx, (vid, url) in enumerate(candidates):
        if len(downloaded) >= needed:
            break
        out = dest_dir / f"clip_{idx}_{vid}.mp4"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = resp.read()
            if len(raw) < 50_000:
                continue
            out.write_bytes(raw)
            downloaded.append(out)
            print(f"[render_cinematic] Downloaded clip {len(downloaded)}/{needed}: {out.name} ({len(raw)//1024} KB)", flush=True)
        except Exception as exc:
            print(f"[render_cinematic] Skip clip {vid}: {exc}", file=sys.stderr, flush=True)

    return downloaded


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

            # Format chunk words: yellow highlight for *word, white for others, uppercase for Shorts punch
            styled_words = []
            for tok in chunk.split():
                hi = tok.startswith("*")
                clean = tok.lstrip("*").replace("{", "").replace("}", "")
                clean = clean.replace("i", "İ").replace("ı", "I").upper()
                if hi:
                    styled_words.append(r"{\c&H004DD8FF&}" + clean + r"{\c&H00FFFFFF&}")
                else:
                    styled_words.append(clean)
            text_ass = r"{scx88scy88	(0,95,scx100scy100)}" + " ".join(styled_words)
            events.append((start_t, float(lines_meta[i]["end"]), text_ass))

    # Clean end times so captions never overlap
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
Style: Default,DejaVu Sans,84,&H00FFFFFF,&H004DD8FF,&H00121212,&H90000000,-1,0,0,0,100,100,0,0,1,8,4,2,65,65,430,1
Style: Hook,DejaVu Sans,52,&H00FFFFFF,&H00FFFFFF,&H00121212,&HB0121212,-1,0,0,0,100,100,0,0,3,14,0,8,70,70,155,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    title_badge = str(script.get("title", "")).strip().replace("{", "").replace("}", "")
    body_lines = []
    if title_badge:
        body_lines.append(
            f"Dialogue: 1,{fmt_ass_time(0.05)},{fmt_ass_time(min(3.2, dur))},Hook,,0,0,0,,{{\fad(120,260)}}{title_badge}"
        )
    for st, et, txt in final_events:
        body_lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(et)},Default,,0,0,0,,{txt}")

    out_ass.write_text(header + "\n".join(body_lines) + "\n", encoding="utf-8")


def render_cinematic(proj_dir: Path, out_mp4: Path) -> None:
    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("PIXABAY_API_KEY not configured")

    script = json.loads((proj_dir / "script.json").read_text(encoding="utf-8"))
    lines_data = json.loads((proj_dir / "data/lines.json").read_text(encoding="utf-8"))
    words_data = json.loads((proj_dir / "data/words.json").read_text(encoding="utf-8"))
    audio_wav = proj_dir / "data/mix.wav"
    if not audio_wav.is_file():
        audio_wav = proj_dir / "data/narration.wav"

    dur = float(lines_data["duration"])
    lines_meta = lines_data["lines"]
    n_shots = len(lines_meta)

    queries = build_queries(script)
    clips_dir = proj_dir / "assets/clips"
    clips = fetch_pixabay_clips(api_key, queries, clips_dir, needed=n_shots)
    if len(clips) < 2:
        raise RuntimeError(f"Too few Pixabay clips fetched ({len(clips)})")

    # Compute exact segment durations covering [0, dur] seamlessly
    starts = [0.0] + [max(0.1, float(lines_meta[i]["start"]) - 0.08) for i in range(1, n_shots)]
    seg_durs = []
    for i in range(n_shots):
        end_t = starts[i + 1] if i + 1 < n_shots else dur
        seg_durs.append(max(0.4, end_t - starts[i]))

    # Render each graded 1080x1920 30fps segment
    segs_dir = proj_dir / "assets/segs"
    segs_dir.mkdir(parents=True, exist_ok=True)
    seg_files: list[Path] = []
    for i, sd in enumerate(seg_durs):
        src_clip = clips[i % len(clips)]
        seg_out = segs_dir / f"seg_{i:02d}.mp4"
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            "fps=30,"
            "setsar=1,"
            "eq=contrast=1.08:saturation=1.14:brightness=-0.05,"
            "vignette=PI/4.5"
        )
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-stream_loop", "-1", "-i", str(src_clip),
                "-t", f"{sd:.3f}",
                "-vf", vf,
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                str(seg_out),
            ],
            check=True,
        )
        seg_files.append(seg_out)

    concat_txt = segs_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{sf.resolve()}'" for sf in seg_files) + "\n",
        encoding="utf-8",
    )

    ass_file = proj_dir / "assets/captions.ass"
    build_ass_subtitles(script, lines_data, words_data, ass_file)

    # Escape path for FFmpeg ass filter
    ass_escaped = str(ass_file.resolve()).replace("\\", "/").replace(":", "\\:")
    overlay_vf = (
        f"drawbox=x=54:y=72:w=972:h=10:color=white@0.22:t=fill,"
        f"drawbox=x=54:y=72:w='max(12,972*min(1,t/{dur:.3f}))':h=10:color=0xFFD84D@0.95:t=fill,"
        f"ass='{ass_escaped}'"
    )

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(audio_wav),
            "-vf", overlay_vf,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    if not out_mp4.is_file() or out_mp4.stat().st_size < 100_000:
        raise RuntimeError("Cinematic MP4 render output missing or too small")
    print(f"[render_cinematic] RENDER_OK {out_mp4} ({out_mp4.stat().st_size // 1024} KB, {len(clips)} real HD clips)", flush=True)


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: render_cinematic.py <project_dir> <out_mp4>", file=sys.stderr)
        return 1
    render_cinematic(Path(sys.argv[1]), Path(sys.argv[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
