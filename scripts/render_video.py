"""Animated scene: Gemini writes a StudioKit Remotion component, which is type-checked, rendered and reviewed."""
from __future__ import annotations

import base64
import json
import math
import os
import re
import subprocess
from pathlib import Path

from common import ROOT, gemini_text, strip_code_fence, write_json

FPS = 30
REMOTION_DIR = ROOT / "remotion"
SCENE_FILE = REMOTION_DIR / "src" / "EpisodeScene.tsx"
ART_FILE = REMOTION_DIR / "src" / "Art.tsx"
MAX_ATTEMPTS = 5
MAX_POLISH = 2  # extra takes spent on a video that is already usable
ALLOWED_IMPORTS = {"react", "remotion", "@remotion/paths", "@remotion/noise", "./StudioKit", "./Art"}
FORBIDDEN_CODE = re.compile(r"\b(fetch|require|import|eval)\s*\(|\b(process|window|document|globalThis)\.|Math\.random")

# All text goes through StudioKit, which keeps it in fixed places.
RAW_TEXT = re.compile(r"<(?:text|tspan|textPath|foreignObject|div|span|p|h[1-6])\b")
OVERLAYS = ("CalloutPill", "TimeSkipBanner", "DialGauge", "StatusStamp")

# Mean luma deviation of the center stage; an empty StudioStage scores 2 (cream) to 4.5 (navy).
MIN_RICHNESS = 6.0

SCENE_PROMPT = """You are the lead 2D cel-shaded animator of a Turkish science Shorts channel (bold #141414 ink outlines, 2-tone shading, clear visual storytelling).

EPISODE TITLE: {title}
ART DIRECTION: {visual_hint}
STAGE THEME: "{stage}"
FORMAT: 1080x1920 vertical, {fps} fps, {total_frames} frames.
ART ZONE: keep every important part of the illustration inside y = 320..1210 and x = 60..1020. Text has its own fixed places above and below it; subtitles and the Shorts UI use the rest. Plain backgrounds (sky, sea, ground) may fill the whole frame.

NARRATION TIMELINE ({beat_count} beats; illustrate what each sentence says, in sync):
{timeline}

DESIGN SYSTEM, exported from "./StudioKit":
- `INK`, `FONT`, and `COLORS` (flat hex strings: yellow, red, green, blue, orange, purple, cream, navy, slate, white, ink) for SVG fill/stroke
- `<StudioStage theme="{stage}" headerTag="SHORT TURKISH TAG">...</StudioStage>`
- `<BeatLayer startFrame={{0}} endFrame={{90}}>{{(localFrame, duration) => ( ... )}}</BeatLayer>`
- `<CurvedArrow d="M 320 340 Q 440 280 510 420" localFrame={{localFrame}} />` (inside <svg>)

TEXT OVERLAYS, also from "./StudioKit". They place themselves; put them AFTER `</svg>`, never inside it:
- `<CalloutPill slot="top|bottom|left|right" text="35°C" color="yellow|red|green|blue|orange|purple|white|dark" localFrame={{localFrame}} />`
  top = above the art, bottom = below it, left + right = below it side by side, to name the two halves of a comparison. Max 22 characters (left/right: 12).
- `<DialGauge label="HIZ" valueText="0 km/s" percent={{15}} localFrame={{localFrame}} />` takes the "top" slot
- `<StatusStamp kind="check|cross" localFrame={{localFrame}} />` top right corner
- `<TimeSkipBanner label="8 DAKİKA SONRA" localFrame={{localFrame}} />` top edge, max 16 characters
Per beat: at most one overlay per slot, and "bottom" never together with "left"/"right". These overlays are the ONLY text: no `<text>`, `<div>` or `<span>` of your own.

ART LIBRARY, exported from "./Art" (SVG, use inside <svg>). Subjects are drawn around their own center and take `x y scale rotate flip f` plus the props shown; most are about 600 px wide at scale 1. Settings fill the frame and take no x/y.
{library}
- Helpers for your own shapes: `<Solid d={{...}} fill="#RRGGBB">clipped stripes or spots</Solid>` (ink outline and shadow included; fill must be 6-digit hex), `ellipse(cx, cy, rx, ry)` and `roundRect(x, y, w, h, r)` return path data for `d`.

TYPESCRIPT RULES:
- Never write `<text>`, not even for small labels inside the art. Code containing it is rejected.
- Import only from "react", "remotion", "@remotion/paths" (`evolvePath`), "@remotion/noise" (`noise2D("seed", x, y)`, always three arguments), "./StudioKit" and "./Art".
- Easing: only `Easing.in(Easing.quad)`, `Easing.out(Easing.cubic)`, `Easing.inOut(Easing.ease)` style calls.
- Every `interpolate` passes `{{ extrapolateLeft: "clamp", extrapolateRight: "clamp" }}`.
- No Math.random(), network access, external images, or CSS transitions/keyframes.

CRAFT RULES:
1. Export `export const EpisodeScene: React.FC = () => {{ ... }}` wrapped in `<StudioStage>`.
2. One `<BeatLayer>` per beat, containing `<svg viewBox="0 0 1080 1920" width="1080" height="1920">` plus optional text overlays after it.
3. ART LIBRARY FIRST. Whenever the library has the subject or the setting, use it; never redraw it yourself. Start each `<svg>` with a full-frame setting that fits the sentence, then place the hero large (600 px or more) inside the art zone.
   - Animate it: move x/y/rotate/scale with `interpolate` or `spring`, and always pass `f={{localFrame}}`. Something must visibly happen in every beat: an approach, a fall, a race, a break-up, a zoom.
   - Show cause and effect with several library items together (e.g. a planet, a satellite and signal rings), plus arrows.
   - Draw your own shapes only for what is missing. Build them from `<Solid>` shapes with the real silhouette and all key parts, defined once as a component and reused.
   - Keep the same subject looking the same in every beat.
   - Library animals and people already have faces. Never add eyes to anything.
   - Every beat has a setting, close-ups and comparisons too; never a plain or black background.
   - The whole hero stays inside the art zone, so a scale above 1.3 is rarely right.
   - `<CurvedArrow>` only points from one thing to another; it is never a hook, a wound or decoration.
4. Change composition between beats (wide shot, close-up, cutaway, side-by-side comparison, scale chart). Never repeat one layout with new text.
5. Use an overlay or arrow only where it explains the sentence; most beats need one pill or none, because subtitles already show the words. Correct Turkish only.
6. Show only numbers that the narration states, exactly as stated: if it says "a thousand times", write "1000x", not a value of your own.
7. The first 2 seconds must be the most striking image of the video.
8. Return ONLY the complete TSX in one ```tsx fence.
"""

FIX_PROMPT = """This Remotion `EpisodeScene.tsx` needs fixing. Fix ALL the problems and keep everything else intact.

PROBLEMS:
{problems}

ORIGINAL BRIEF:
{brief}

CURRENT CODE:
```tsx
{code}
```

Return ONLY the complete fixed TSX in one ```tsx fence.
"""

REVIEW_PROMPT = """This contact sheet shows one frame per narration beat of a Turkish 2D science Short, in reading order (left to right, top to bottom). Narration per beat:
{timeline}

You are a strict art director. Report only clear, visible defects: text overlapping text or the hero, text cut off at the edge, misspelled Turkish, an unrecognizable or missing subject, a picture contradicting its sentence, wrong numbers, a subject without its key parts (an animal without head, legs or wings), a subject that is small in a mostly empty frame, a blank backdrop without any setting, a recurring subject that looks different between beats. Ask for each frame: would a viewer recognize this without the label? Subtitles near the bottom and the progress bar are added later; ignore them. Do not report matters of taste.
Write each problem in Turkish. Return JSON: {{"problems": ["Sahne 3: ..."]}} (Sahne = beat number) with an empty list when the video is good."""


def build_subtitles(words: list[dict]) -> list[dict]:
    """Group words into short captions that never run across a sentence."""
    groups: list[list[dict]] = []
    for word in words:
        group = groups[-1] if groups else None
        if (
            group
            and group[-1]["line"] == word["line"]
            and len(group) < 3
            and sum(len(w["text"]) for w in group) + len(word["text"]) <= 22
        ):
            group.append(word)
        else:
            groups.append([word])
    return [
        {
            "start": g[0]["start"],
            "end": g[-1]["end"],
            "words": [{k: w[k] for k in ("text", "start", "end")} for w in g],
        }
        for g in groups
    ]


def build_beats(lines: list[dict], total_frames: int) -> list[dict]:
    """One beat per line; beats touch each other and cover the whole video."""
    starts = [0]
    for line in lines[1:]:
        starts.append(max(starts[-1] + 15, round(line["start"] * FPS)))
    ends = starts[1:] + [max(starts[-1] + 15, total_frames)]
    return [{"start": s, "end": e, "text": line["text"]} for s, e, line in zip(starts, ends, lines)]


def art_library() -> str:
    """Describe every drawing in Art.tsx from its comment and its own props."""
    items = re.findall(
        r"/\*\* ([^\n]+) \*/\nexport const (\w+): React\.FC<(?:ArtProps)?(?: & )?(?:\{ ?(.*?) ?\})?>", ART_FILE.read_text(encoding="utf-8")
    )
    return "\n".join(f"- `<{name}>` {doc}" + (f" Props: `{props}`" if props else "") for doc, name, props in items)


def check_source(code: str) -> list[str]:
    problems = []
    if "export const EpisodeScene" not in code:
        problems.append("`export const EpisodeScene` is missing (the answer may have been cut off).")
    for module in re.findall(r"""(?:from|import)\s+["']([^"']+)["']""", code):
        if module not in ALLOWED_IMPORTS:
            problems.append(f'Import from "{module}" is not allowed.')
    if match := FORBIDDEN_CODE.search(code):
        problems.append(f"Forbidden code: `{match.group(0)}`.")
    if match := RAW_TEXT.search(code):
        problems.append(f"`{match.group(0)}>` is not allowed: show text only with the StudioKit overlays.")
    for svg in re.findall(r"<svg\b.*?</svg>", code, re.S):
        problems += [f"<{name}> is inside an <svg>; move it after </svg>." for name in OVERLAYS if f"<{name}" in svg]
    for i, beat in enumerate(re.findall(r"<BeatLayer\b.*?</BeatLayer>", code, re.S), 1):
        slots = re.findall(r"""slot=\{?["'](\w+)["']""", beat) + ["top"] * beat.count("<DialGauge")
        if len(slots) != len(set(slots)) or ("bottom" in slots and {"left", "right"} & set(slots)):
            problems.append(f"BeatLayer {i}: overlays share a place ({', '.join(slots)}); keep one per slot.")
    return problems


def _run_node(args: list[str]) -> subprocess.CompletedProcess:
    # Generated code is built and run here, so it gets no access to the API keys.
    env = {k: v for k, v in os.environ.items() if not re.search(r"KEY|TOKEN|SECRET|ACCOUNT", k)}
    return subprocess.run(["npx", "--no-install", *args], cwd=REMOTION_DIR, env=env, capture_output=True, text=True)


def _gray_frame(video: Path, seconds: float) -> bytes:
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{seconds:.3f}", "-i", str(video), "-frames:v", "1",
         "-vf", "crop=900:850:90:330,scale=90:85", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        check=True, capture_output=True,
    ).stdout


def find_empty_beats(video: Path, beats: list[dict]) -> list[str]:
    """Find beats with nothing in the center stage. (StudioKit's camera push rules out frozen ones.)"""
    problems = []
    for i, beat in enumerate(beats, 1):
        frame = _gray_frame(video, (beat["start"] * 2 + beat["end"] * 3) / 5 / FPS)
        mean = sum(frame) / max(1, len(frame))
        richness = sum(abs(v - mean) for v in frame) / max(1, len(frame))
        print(f"[render] beat {i}: richness={richness:.1f}", flush=True)
        if richness < MIN_RICHNESS:
            problems.append(f"Beat {i}: the center stage is almost empty; draw a large hero illustration.")
    return problems


def contact_sheet(video: Path, beats: list[dict], out: Path) -> None:
    frames = "+".join(f"eq(n,{(b['start'] * 2 + b['end'] * 3) // 5})" for b in beats)
    rows = math.ceil(len(beats) / 4)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video),
         "-vf", f"select='{frames}',scale=360:640,tile=4x{rows}:padding=8", "-frames:v", "1", "-q:v", "3", str(out)],
        check=True,
    )


def review(video: Path, beats: list[dict], timeline: str, sheet: Path) -> list[str] | None:
    """Let Gemini look at the result. None means the review failed, which never blocks the episode."""
    try:
        contact_sheet(video, beats, sheet)
        image = {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(sheet.read_bytes()).decode()}}
        answer = gemini_text([image, {"text": REVIEW_PROMPT.format(timeline=timeline)}], temperature=0.1, as_json=True)
        return [str(p) for p in json.loads(strip_code_fence(answer)).get("problems", [])][:10]
    except Exception as exc:
        print(f"[render] Visual review skipped: {exc}", flush=True)
        return None


def render_scene(episode: dict, words: list[dict], lines: list[dict], duration: float, work_dir: Path) -> tuple[Path, list[str]]:
    """Return the silent video and the defects left in it. Keeps the best usable take if later attempts get worse."""
    total_frames = math.ceil(duration * FPS)
    beats = build_beats(lines, total_frames)
    timeline = "\n".join(
        f'- Beat {i} (frames {b["start"]}..{b["end"]}): "{b["text"]}"' for i, b in enumerate(beats, 1)
    )
    brief = SCENE_PROMPT.format(
        title=episode["title"],
        visual_hint=episode["visual_hint"],
        stage="navy" if episode["theme"] == "space" else "cream",
        fps=FPS,
        total_frames=total_frames,
        beat_count=len(beats),
        timeline=timeline,
        library=art_library(),
    )
    props = work_dir / "props.json"
    write_json(props, {"fps": FPS, "totalFrames": total_frames, "subtitles": build_subtitles(words)})

    code, problems, best, best_remarks, polish = "", [], None, [], 0
    for attempt in range(1, MAX_ATTEMPTS + 1):
        prompt = FIX_PROMPT.format(problems="\n".join(problems), brief=brief, code=code) if code else brief
        print(f"[render] Scene attempt {attempt}/{MAX_ATTEMPTS}", flush=True)
        try:
            answer = gemini_text([{"text": prompt}], temperature=0.25 if code else 0.55)
            if answer.count("```") % 2:
                raise RuntimeError("The answer was cut off")
            code = strip_code_fence(answer)
        except RuntimeError as exc:  # keep the previous code and ask again
            print(f"[render] {exc}", flush=True)
            continue

        problems = check_source(code)
        if not problems:
            SCENE_FILE.write_text(code + "\n", encoding="utf-8")
            result = _run_node(["tsc", "--noEmit"])
            if result.returncode:
                problems = [(result.stdout + result.stderr).strip()[-2500:]]
        if not problems:
            video = work_dir / f"take{attempt}.mp4"
            result = _run_node([
                "remotion", "render", "src/index.tsx", "EpisodeVideo", str(video), f"--props={props}",
                "--codec=h264", "--crf=18", "--pixel-format=yuv420p", "--muted", "--overwrite", "--log=error",
                *([f"--browser-executable={os.environ['REMOTION_BROWSER']}"] if os.environ.get("REMOTION_BROWSER") else []),
            ])
            if result.returncode or not video.is_file():
                problems = ["Rendering failed: " + (result.stderr or result.stdout).strip()[-2000:]]
            else:
                problems = find_empty_beats(video, beats)
                if not problems:
                    found = review(video, beats, timeline, work_dir / "contact_sheet.jpg")
                    problems = found or []
                    remarks = ["Görsel inceleme yapılamadı: tüm sahneleri dikkatle izle."] if found is None else found
                    if best is None or len(remarks) <= len(best_remarks):
                        best, best_remarks = video, remarks
                    polish += 1
                    if polish > MAX_POLISH:
                        break
        if not problems:
            break
        print("[render] Problems:\n  " + "\n  ".join(problems), flush=True)

    if best is None:
        raise RuntimeError(f"No usable scene after {MAX_ATTEMPTS} attempts")
    contact_sheet(best, beats, work_dir / "contact_sheet.jpg")  # of the chosen take, not the last one
    print(f"[render] Using {best.name} ({len(best_remarks)} open remarks)", *best_remarks, sep="\n  ", flush=True)
    return best, best_remarks


def mux(video: Path, audio: Path, out_mp4: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)],
        check=True,
    )
