#!/usr/bin/env python3
"""Optional free 3D/X-ray background visual generator for hybrid Inside Out Shorts.

Generates 4 cohesive 9:16 3D medical/X-ray illustrations for a project's script.json
and writes proj_dir/assets/manifest.json so main.js can render them with Ken Burns
motion behind the vector overlays and captions.

Free providers (tried in order, zero pip dependencies):
  1. Pollinations.ai free Flux endpoint (no API key needed)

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
    # JPEG or PNG magic header
    return data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n")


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
    base_style = (
        "cinematic 3D medical scientific illustration, glowing cyan and warm coral X-ray cutaway, "
        "clean dark navy studio background, ultra sharp volumetric lighting, Pixar-meets-anatomical 3D render, "
        "vertical 9:16 composition, centered subject, NO text, NO words, NO letters, NO watermark"
    )
    # Group 8 lines into 4 visual beats (2 lines per beat)
    prompts: list[str] = []
    step = max(1, len(lines) // 4)
    for b in range(4):
        chunk = lines[b * step : (b + 1) * step]
        beat_text = " ".join(str(c.get("text", "")) for c in chunk).strip()
        prompt = f"{title}. Scene focus: {beat_text[:180]}. {base_style}"
        prompts.append(prompt)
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

    # Map every shot index to the closest available generated visual
    shot_map: dict[str, str] = {}
    num_shots = max(8, len(lines))
    for s_idx in range(num_shots):
        bucket = min(3, (s_idx * 4) // num_shots)
        chosen = generated_files[bucket]
        if not chosen:
            chosen = next((f for f in generated_files if f), None)
        if chosen:
            shot_map[str(s_idx)] = chosen

    manifest_path.write_text(json.dumps({"shots": shot_map}, indent=2) + "\n", encoding="utf-8")
    print(f"[generate_visuals] Hybrid 3D visuals ready ({valid_count}/4 scenes mapped across {num_shots} shots).", flush=True)
    return True


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/generate_visuals.py <project_dir>", file=sys.stderr)
        return 1
    proj_dir = Path(sys.argv[1]).resolve()
    generate_for_project(proj_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
