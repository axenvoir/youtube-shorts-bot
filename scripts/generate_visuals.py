#!/usr/bin/env python3
"""Optional free 3D/cutaway background visual generator for hybrid Shorts.

Automatically adapts 3D art direction to the episode's pillar:
  - Space & Physics
  - Animals & Nature
  - Engineering & Tech
  - Human Body & Biology (default)

Fails gracefully: if network or image validation fails, cleans up manifest.json
so the video still renders cleanly using the upgraded 2D Canvas engine.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/1.0 (+https://github.com/axenvoir/youtube-shorts-bot)"


def is_valid_image(data: bytes) -> bool:
    if len(data) < 12_000:
        return False
    return data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n")


def detect_visual_style(title: str, lines_text: str) -> str:
    blob = f"{title} {lines_text}".lower()
    if any(w in blob for w in ("jupiter", "earth", "space", "planet", "sun", "moon", "black hole", "mars", "gravity", "asteroid", "orbit", "galaxy")):
        return (
            "cinematic 3D space science documentary render, dramatic cosmic lighting, glowing cyan telemetry aura, "
            "deep space navy background, ultra sharp volumetric detail, vertical 9:16 composition, centered subject, "
            "NO text, NO words, NO letters, NO watermark"
        )
    if any(w in blob for w in ("shark", "shrimp", "octopus", "bee", "cheetah", "whale", "spider", "animal", "ocean", "ant", "dolphin", "eagle")):
        return (
            "cinematic 3D wildlife documentary render with glowing X-ray biology highlight, crisp studio lighting, "
            "deep ocean or dark natural background, ultra sharp detail, vertical 9:16 composition, centered subject, "
            "NO text, NO words, NO letters, NO watermark"
        )
    if any(w in blob for w in ("airplane", "plane", "engine", "microwave", "elevator", "submarine", "bridge", "rocket", "lightning", "phone", "battery", "car", "train")):
        return (
            "cinematic 3D engineering cutaway render, glowing cyan and amber mechanical interior, dark technical studio "
            "background, ultra sharp volumetric lighting, vertical 9:16 composition, centered subject, "
            "NO text, NO words, NO letters, NO watermark"
        )
    return (
        "cinematic 3D medical scientific illustration, glowing cyan and warm coral X-ray cutaway, "
        "clean dark navy studio background, ultra sharp volumetric lighting, Pixar-meets-anatomical 3D render, "
        "vertical 9:16 composition, centered subject, NO text, NO words, NO letters, NO watermark"
    )


def fetch_pollinations_image(prompt: str, seed: int, timeout: int = 45) -> bytes:
    encoded = urllib.parse.quote(prompt, safe="")
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width=720&height=1280&seed={seed}&nologo=true&enhance=false"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    if not is_valid_image(data):
        raise RuntimeError(f"Invalid image payload ({len(data)} bytes)")
    return data


def build_scene_prompts(title: str, lines: list[dict]) -> list[str]:
    all_text = " ".join(str(c.get("text", "")) for c in lines)
    base_style = detect_visual_style(title, all_text)
    prompts: list[str] = []
    step = max(1, len(lines) // 4)
    for b in range(4):
        chunk = lines[b * step : (b + 1) * step]
        beat_text = " ".join(str(c.get("text", "")) for c in chunk).strip()
        prompts.append(f"{title}. Scene focus: {beat_text[:180]}. {base_style}")
    return prompts


def generate_for_project(proj_dir: Path) -> bool:
    if os.environ.get("ENABLE_AI_VISUALS", "1").strip() == "0":
        print("[generate_visuals] Disabled via ENABLE_AI_VISUALS=0", flush=True)
        return False

    script_path = proj_dir / "script.json"
    if not script_path.is_file():
        return False

    script = json.loads(script_path.read_text(encoding="utf-8"))
    title = script.get("title", proj_dir.name)
    lines = script.get("lines") or []
    if not lines:
        return False

    assets_dir = proj_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = assets_dir / "manifest.json"

    prompts = build_scene_prompts(title, lines)
    generated_files: list[str | None] = []
    base_seed = abs(hash(proj_dir.name)) % 100000

    for idx, prompt in enumerate(prompts):
        out_file = assets_dir / f"scene_{idx}.jpg"
        try:
            print(f"[generate_visuals] Fetching 3D visual {idx + 1}/4...", flush=True)
            img_bytes = fetch_pollinations_image(prompt, seed=base_seed + idx * 17)
            out_file.write_bytes(img_bytes)
            generated_files.append(f"assets/scene_{idx}.jpg")
        except Exception as exc:
            print(f"[generate_visuals] Scene {idx + 1} skipped: {exc}", file=sys.stderr, flush=True)
            generated_files.append(None)

    valid_count = sum(1 for f in generated_files if f)
    if valid_count < 2:
        print(f"[generate_visuals] Only {valid_count}/4 visuals succeeded; falling back to pure 2D Canvas.", flush=True)
        if manifest_path.exists():
            manifest_path.unlink()
        return False

    shot_map: dict[str, str] = {}
    num_shots = max(8, len(lines))
    for s_idx in range(num_shots):
        bucket = min(3, (s_idx * 4) // num_shots)
        chosen = generated_files[bucket] or next((f for f in generated_files if f), None)
        if chosen:
            shot_map[str(s_idx)] = chosen

    manifest_path.write_text(json.dumps({"shots": shot_map}, indent=2) + "\n", encoding="utf-8")
    print(f"[generate_visuals] Hybrid 3D visuals ready ({valid_count}/4 scenes mapped across {num_shots} shots).", flush=True)
    return True


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/generate_visuals.py <project_dir>", file=sys.stderr)
        return 1
    generate_for_project(Path(sys.argv[1]).resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
