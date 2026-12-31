#!/usr/bin/env python3
"""Generate theme-aware 3D vertical scene visuals (9:16) via Pollinations.ai (free, zero API key).

Supports Turkish & English episodes across 4 science pillars (Space, Animals, Engineering, Human Body).
If script.json includes a `visual_hint` (English scene description), it is used directly for sharp 3D renders.
Gracefully falls back to 2D Canvas on any network/rate-limit error.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "youtube-shorts-bot/1.0 (+https://github.com/axenvoir/youtube-shorts-bot)"

THEMES = {
    "space": {
        "keywords": (
            "jupiter", "jüpiter", "sun", "güneş", "moon", "ay ", "black hole", "kara delik",
            "planet", "gezegen", "space", "uzay", "orbit", "yörünge", "earth", "dünya",
            "gravity", "yerçekimi", "asteroid", "mars", "star", "yıldız", "galaxy", "galaksi",
        ),
        "style": "cinematic 3D cosmic science render, deep space lighting, volumetric nebulae, NASA/Kurzgesagt realism, ultra sharp, vertical 9:16 composition, no text, no watermark",
    },
    "animals": {
        "keywords": (
            "shark", "köpekbalığı", "octopus", "ahtapot", "shrimp", "karides", "bee", "arı",
            "whale", "balina", "ocean", "okyanus", "animal", "hayvan", "cheetah", "çita",
            "deep sea", "derin deniz", "insect", "böcek", "nature", "doğa", "tardigrade",
        ),
        "style": "cinematic 3D wildlife and nature science visualization, National Geographic macro lighting, dramatic dark bioluminescent backdrop, ultra sharp, vertical 9:16 composition, no text, no watermark",
    },
    "engineering": {
        "keywords": (
            "plane", "uçak", "engine", "motor", "microwave", "mikrodalga", "lightning", "yıldırım",
            "elevator", "asansör", "battery", "batarya", "phone", "telefon", "bridge", "köprü",
            "rocket", "roket", "skyscraper", "gökdelen", "submarine", "denizaltı", "reactor", "robot",
        ),
        "style": "cinematic 3D engineering cutaway render, glowing cyan and amber technical highlights, dark studio backdrop, Blender Cycles realism, ultra sharp, vertical 9:16 composition, no text, no watermark",
    },
    "body": {
        "keywords": (),
        "style": "cinematic 3D medical X-ray and anatomy visualization, glowing cyan and warm amber internal highlights, dark dramatic navy backdrop, ultra sharp, vertical 9:16 composition, no text, no watermark",
    },
}


def detect_theme(blob: str) -> str:
    low = blob.lower()
    for name in ("space", "animals", "engineering"):
        if any(kw in low for kw in THEMES[name]["keywords"]):
            return name
    return "engineering"


def build_prompt(subject: str, phase: str, theme: str) -> str:
    style = THEMES[theme]["style"]
    return f"{subject}, {phase}, {style}"


def fetch_image(prompt: str, dest: Path, seed: int, timeout: int = 35) -> bool:
    encoded = urllib.parse.quote(prompt, safe="")
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width=720&height=1280&nologo=true&enhance=true&seed={seed}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        if len(data) < 8000:
            return False
        dest.write_bytes(data)
        return True
    except Exception as exc:
        print(f"[generate_visuals] Skip {dest.name}: {exc}", file=sys.stderr, flush=True)
        return False


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: generate_visuals.py <project_dir>", file=sys.stderr)
        return 1
    if os.environ.get("DISABLE_HYBRID_VISUALS", "").strip() == "1":
        return 0

    proj_dir = Path(sys.argv[1])
    script_file = proj_dir / "script.json"
    if not script_file.is_file():
        return 0

    script = json.loads(script_file.read_text(encoding="utf-8"))
    title = str(script.get("title", proj_dir.name))
    lines = script.get("lines", [])
    blob = title + " " + " ".join(str(l.get("text", "")) for l in lines)
    theme = str(script.get("visual_theme", "")).strip().lower()
    if theme not in THEMES:
        theme = detect_theme(blob)
    subject = str(script.get("visual_hint", "")).strip() or title

    assets_dir = proj_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    phases = [
        ("scene_0.jpg", "dramatic opening hook scene, wide cinematic view"),
        ("scene_1.jpg", "scientific close-up cross-section showing the physical mechanism in action"),
        ("scene_2.jpg", "intense climax moment with glowing energy and dramatic contrast"),
        ("scene_3.jpg", "calm resolution visual showing the surprising scientific outcome"),
    ]

    base_seed = int(hashlib.sha256(proj_dir.name.encode("utf-8")).hexdigest()[:8], 16) % 100000
    generated: dict[str, str] = {}

    for idx, (fname, phase) in enumerate(phases):
        out_path = assets_dir / fname
        prompt = build_prompt(subject, phase, theme)
        if fetch_image(prompt, out_path, seed=base_seed + idx * 17):
            generated[str(idx * 2)] = f"assets/{fname}"
            generated[str(idx * 2 + 1)] = f"assets/{fname}"

    if generated:
        manifest = {"theme": theme, "shots": generated}
        (assets_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"[generate_visuals] Generated {len(set(generated.values()))} 3D scenes (theme={theme})", flush=True)
    else:
        print("[generate_visuals] No 3D scenes fetched; falling back cleanly to 2D Canvas.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
