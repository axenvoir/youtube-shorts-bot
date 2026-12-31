#!/usr/bin/env python3
"""Automatic YouTube Shorts episode generator for axenvoir/youtube-shorts-bot.

Generates new 2D Inside Out episodes (script.json, shots.js, metadata.txt) and
appends them to TOPICS_QUEUE.json using free-tier LLM APIs with automatic fallback:
  1. Google Gemini API  (GEMINI_API_KEY)
  2. Groq API           (GROQ_API_KEY)
  3. OpenRouter API     (OPENROUTER_API_KEY)

Zero external pip dependencies (uses Python stdlib urllib.request).
Validates JSON structure, deduplication against TOPIC_LOG.md & TOPICS_QUEUE.json,
and runs `node --input-type=module --check` on generated shots.js before saving.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_FILE = ROOT / "TOPICS_QUEUE.json"
LOG_FILE = ROOT / "TOPIC_LOG.md"
EPISODES_DIR = ROOT / "episodes"

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "google/gemini-2.0-flash-exp:free").strip()

USER_AGENT = "youtube-shorts-bot/1.0 (+https://github.com/axenvoir/youtube-shorts-bot)"

SYSTEM_PROMPT = """You are an expert science YouTube Shorts writer and 2D HTML5 Canvas animator for a global English "What Happens If...?" curiosity & science channel covering 4 pillars: (1) Space & Physics, (2) Animals & Nature, (3) Engineering & Everyday Tech, and (4) Human Body & Biology.

Return ONLY a single valid JSON object (no markdown fences, no commentary) with this exact schema:
{
  "slug": "kebab-case-ascii-slug",
  "topic": "What happens if ...?",
  "title": "35-60 character click-worthy English title",
  "description": "2 short engaging paragraphs (under 350 chars total).",
  "hashtags": "#shorts #humanbody #science #whathappensif #biology",
  "sources": [
    "Authoritative source 1 (e.g. Cleveland Clinic, Mayo Clinic, Harvard Health, NIH, peer-reviewed journal)",
    "Authoritative source 2"
  ],
  "lines": [
    { "text": "Spoken line 1...", "caps": "Short *hook | two *chunks" }
  ],
  "shots_js": "// full ES module code for src/shots.js"
}

STRICT CONTENT RULES:
1. Exactly 8 objects in "lines", total spoken words across all 8 lines between 85 and 115 words (~35 seconds).
2. Line 0 MUST hook immediately in the first 2 seconds with a surprising claim/consequence. NEVER start with "Hey guys", "Did you know", or "Welcome back".
3. Write simple, universal global English (A2-B1 level, easy for non-native viewers & YouTube Auto-Dubbing). Use metric units (liters, °C, hours—never Fahrenheit or gallons). Include a mid-video twist at line 4, and write line 7 so it loops smoothly back into line 0. Accurate science, no gore.
4. Every "caps" string uses pipe-separated 1-3 word chunks with an asterisk before the highlighted word, e.g. "Pull the *finger | space gets *wider".
5. "title" must be 30 to 60 characters. "slug" must be lowercase letters, numbers, and hyphens only (3-32 chars).

STRICT shots_js RULES (CRITICAL - MUST PASS node --input-type=module --check):
1. Start with these exact 3 import lines:
   import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, rr, circle, ell, bigText } from './core/lib.js';
   import { L, Wd, T } from './core/timing.js';
   import * as K from './core/kit.js';
2. Export `export function buildShots()` returning `{ shots: S, cues: CUES }`.
3. Define helpers inside `buildShots()`:
   const S = [], CUES = [];
   const add = (o) => (S.push(o), o);
   const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
   const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);
4. Add exactly 8 shots (`S01` through `S08`) placed with `cut(0)` .. `cut(7)`.
5. ONLY use these verified Kit & Lib functions/constants:
   - Colors: C.red, C.cyan, C.yellow, C.white, C.ink (and hex strings like '#1E4E5F')
   - Shapes/Text: rr(x,y,w,h,r), circle(x,y,r), ell(x,y,rx,ry,rot), bigText(txt,x,y,size,color,rot,scale)
   - Kit: K.room(), K.xray(t), K.man({ x, y, s, arm, eyes, mouth, brow }), K.ARM.point / K.ARM.up / K.ARM.wave, K.pill(text, x, y, size, bg, fg, scale), K.redX(x, y, scale, alpha), K.shockLines(x, y, radius, alpha), K.stopwatch(x, y, scale, angle)
   - Cues: 'whoosh', 'pop', 'slam', 'tock', 'slide'
6. Keep all labels/pills above y=1050 so they never collide with the caption zone (y=1250-1550).
7. Avoid unescaped apostrophes inside single-quoted JS strings (use double quotes for strings containing contractions like "DON'T").
"""


def load_existing_topics_and_slugs() -> tuple[set[str], set[str]]:
    slugs: set[str] = set()
    topics: set[str] = set()

    if QUEUE_FILE.exists():
        data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
        for item in data.get("queue", []):
            if item.get("slug"):
                slugs.add(item["slug"].strip().lower())
            if item.get("topic"):
                topics.add(item["topic"].strip().lower())

    if EPISODES_DIR.is_dir():
        for child in EPISODES_DIR.iterdir():
            if child.is_dir():
                slugs.add(child.name.strip().lower())

    if LOG_FILE.exists():
        for line in LOG_FILE.read_text(encoding="utf-8").splitlines():
            if line.startswith("|"):
                parts = [p.strip().lower() for p in line.split("|")]
                if len(parts) >= 3 and parts[2] and parts[2] not in ("konu", "---"):
                    topics.add(parts[2])

    return slugs, topics


def build_user_prompt(existing_slugs: set[str], existing_topics: set[str]) -> str:
    slug_list = ", ".join(sorted(existing_slugs)) or "(none)"
    topic_list = "\n".join(f"- {t}" for t in sorted(existing_topics)) or "- (none)"
    return (
        "Create ONE brand-new, viral-worthy global English 'What Happens If...?' or 'How Does ... Actually Work?' Short episode. Rotate across Space & Physics, Animals & Nature, Engineering & Tech, and Human Body so the channel never gets stuck on one topic.\n\n"
        f"DO NOT repeat or overlap with any of these existing slugs:\n{slug_list}\n\n"
        f"DO NOT repeat or overlap with any of these existing topics:\n{topic_list}\n\n"
        "Pick a fresh, high-retention global topic (examples: black holes, deep ocean creatures, airplane physics, skyscrapers, lightning, human body mysteries, volcanoes, robotics, etc. — "
        "drinking only milk, skipping sleep, eating ice, holding urine, cold plunge, loud headphones, sugar rush, etc. — "
        "strictly avoiding anything already listed above).\n"
        "Return ONLY the raw JSON object."
    )


def http_post_json(url: str, headers: dict[str, str], payload: dict, timeout: int = 90) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json", "User-Agent": USER_AGENT, **headers}
    req = urllib.request.Request(url, data=body, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code} from {url}: {err_body}") from exc


def call_gemini(user_prompt: str, api_key: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={api_key.strip()}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.85,
            "responseMimeType": "application/json",
        },
    }
    res = http_post_json(url, {}, payload)
    candidates = res.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini returned no candidates: {res}")
    parts = candidates[0].get("content", {}).get("parts") or []
    return "".join(p.get("text", "") for p in parts)


def call_openai_compatible(url: str, api_key: str, model: str, user_prompt: str, extra_headers: dict[str, str] | None = None) -> str:
    headers = {"Authorization": f"Bearer {api_key.strip()}"}
    if extra_headers:
        headers.update(extra_headers)
    payload = {
        "model": model,
        "temperature": 0.85,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    res = http_post_json(url, headers, payload)
    choices = res.get("choices") or []
    if not choices:
        raise RuntimeError(f"Provider returned no choices: {res}")
    return choices[0]["message"]["content"]


def call_any_provider(user_prompt: str) -> tuple[str, str]:
    providers: list[tuple[str, callable]] = []

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        providers.append((f"gemini:{GEMINI_MODEL}", lambda: call_gemini(user_prompt, gemini_key)))

    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        providers.append((
            f"groq:{GROQ_MODEL}",
            lambda: call_openai_compatible(
                "https://api.groq.com/openai/v1/chat/completions",
                groq_key,
                GROQ_MODEL,
                user_prompt,
            ),
        ))

    openrouter_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if openrouter_key:
        providers.append((
            f"openrouter:{OPENROUTER_MODEL}",
            lambda: call_openai_compatible(
                "https://openrouter.ai/api/v1/chat/completions",
                openrouter_key,
                OPENROUTER_MODEL,
                user_prompt,
                extra_headers={"HTTP-Referer": "https://github.com/axenvoir/youtube-shorts-bot"},
            ),
        ))

    if not providers:
        raise RuntimeError(
            "No LLM API key configured. Set GEMINI_API_KEY (recommended), GROQ_API_KEY, or OPENROUTER_API_KEY."
        )

    errors: list[str] = []
    for name, fn in providers:
        try:
            print(f"[generate_episode] Requesting new episode from {name}...", flush=True)
            return name, fn()
        except Exception as exc:
            print(f"[generate_episode] Provider {name} failed: {exc}", file=sys.stderr, flush=True)
            errors.append(f"{name}: {exc}")

    raise RuntimeError("All LLM providers failed: " + " | ".join(errors))


def strip_code_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def validate_episode(ep: dict, existing_slugs: set[str], existing_topics: set[str]) -> list[str]:
    errs: list[str] = []
    required = ["slug", "topic", "title", "description", "hashtags", "sources", "lines", "shots_js"]
    for key in required:
        if key not in ep or not ep[key]:
            errs.append(f"Missing or empty field: {key}")
    if errs:
        return errs

    slug = str(ep["slug"]).strip().lower()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+){1,6}", slug):
        errs.append(f"Invalid slug format: {slug!r}")
    if slug in existing_slugs:
        errs.append(f"Duplicate slug: {slug}")

    topic = str(ep["topic"]).strip()
    if topic.lower() in existing_topics:
        errs.append(f"Duplicate topic: {topic}")

    title = str(ep["title"]).strip()
    if not (20 <= len(title) <= 68):
        errs.append(f"Title length out of range ({len(title)}): {title!r}")

    lines = ep["lines"]
    if not isinstance(lines, list) or not (6 <= len(lines) <= 10):
        errs.append(f"Expected 6-10 lines, got {type(lines).__name__} len={len(lines) if isinstance(lines, list) else 0}")
    else:
        total_words = 0
        for idx, line in enumerate(lines):
            if not isinstance(line, dict) or not line.get("text") or not line.get("caps"):
                errs.append(f"Line {idx} missing text or caps")
                continue
            total_words += len(str(line["text"]).split())
            if "*" not in str(line["caps"]):
                errs.append(f"Line {idx} caps missing * highlight: {line['caps']!r}")
        if not (65 <= total_words <= 140):
            errs.append(f"Word count out of range: {total_words}")

    shots_js = str(ep["shots_js"])
    if "export function buildShots()" not in shots_js:
        errs.append("shots_js missing `export function buildShots()`")

    node_bin = shutil.which("node")
    if node_bin:
        res = subprocess.run(
            [node_bin, "--input-type=module", "--check"],
            input=shots_js,
            text=True,
            capture_output=True,
        )
        if res.returncode != 0:
            errs.append(f"shots_js Node syntax error: {res.stderr.strip()[:300]}")

    return errs


def save_episode(ep: dict) -> Path:
    slug = str(ep["slug"]).strip().lower()
    ep_dir = EPISODES_DIR / slug
    ep_dir.mkdir(parents=True, exist_ok=True)

    sources = [str(s).strip() for s in ep["sources"] if str(s).strip()]
    hashtags = str(ep["hashtags"]).strip()
    if "#shorts" not in hashtags.lower():
        hashtags = "#shorts " + hashtags

    metadata_txt = (
        f"Title:\n{ep['title'].strip()}\n\n"
        f"Description:\n{ep['description'].strip()}\n\n"
        f"Sources:\n" + "\n".join(f"- {s}" for s in sources) + "\n\n"
        f"Hashtags:\n{hashtags}\n"
    )
    (ep_dir / "metadata.txt").write_text(metadata_txt, encoding="utf-8")

    script_json = {
        "title": ep["title"].strip(),
        "voice": "am_michael",
        "speed": 1.08,
        "lead": 0.20,
        "outro": 0.65,
        "gap": 0.12,
        "music": "bed",
        "sources": sources,
        "lines": [
            {"text": str(l["text"]).strip(), "caps": str(l["caps"]).strip()}
            for l in ep["lines"]
        ],
    }
    (ep_dir / "script.json").write_text(
        json.dumps(script_json, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    (ep_dir / "shots.js").write_text(str(ep["shots_js"]).strip() + "\n", encoding="utf-8")

    queue_data = json.loads(QUEUE_FILE.read_text(encoding="utf-8")) if QUEUE_FILE.exists() else {"queue": []}
    queue_data.setdefault("queue", []).append({
        "slug": slug,
        "topic": ep["topic"].strip(),
        "title": ep["title"].strip(),
        "status": "queued",
    })
    QUEUE_FILE.write_text(
        json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return ep_dir


def generate_one(existing_slugs: set[str], existing_topics: set[str], dry_run: bool = False) -> dict:
    last_errors: list[str] = []
    for attempt in range(1, 4):
        prompt = build_user_prompt(existing_slugs, existing_topics)
        if last_errors:
            prompt += "\n\nPrevious attempt had validation errors—fix ALL of them:\n- " + "\n- ".join(last_errors)
        provider, raw = call_any_provider(prompt)
        try:
            ep = json.loads(strip_code_fences(raw))
        except json.JSONDecodeError as exc:
            last_errors = [f"Invalid JSON from {provider}: {exc}"]
            print(f"[generate_episode] Attempt {attempt}/3 JSON error: {exc}", file=sys.stderr, flush=True)
            continue

        errs = validate_episode(ep, existing_slugs, existing_topics)
        if errs:
            last_errors = errs
            print(f"[generate_episode] Attempt {attempt}/3 validation failed: {errs}", file=sys.stderr, flush=True)
            continue

        slug = ep["slug"].strip().lower()
        existing_slugs.add(slug)
        existing_topics.add(ep["topic"].strip().lower())

        if not dry_run:
            ep_dir = save_episode(ep)
            print(f"[generate_episode] Saved {slug} -> {ep_dir} (via {provider})", flush=True)
        else:
            print(f"[generate_episode] DRY-RUN OK: {slug} ({ep['title']}) via {provider}", flush=True)
        return ep

    raise RuntimeError(f"Failed to generate a valid episode after 3 attempts: {last_errors}")


def count_queued() -> int:
    if not QUEUE_FILE.exists():
        return 0
    data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    return sum(1 for item in data.get("queue", []) if item.get("status") == "queued")


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-generate 2D YouTube Shorts episodes into TOPICS_QUEUE.json")
    parser.add_argument("--count", type=int, default=0, help="Generate exactly N new episodes")
    parser.add_argument("--ensure-min", type=int, default=0, help="Top up queue if queued count < M")
    parser.add_argument("--max-new", type=int, default=2, help="Maximum new episodes to generate in a single --ensure-min run")
    parser.add_argument("--dry-run", action="store_true", help="Generate and validate without writing files")
    args = parser.parse_args()

    to_generate = args.count
    if args.ensure_min > 0:
        queued = count_queued()
        needed = max(0, args.ensure_min - queued)
        to_generate = min(needed, max(1, args.max_new)) if needed > 0 else 0
        print(f"[generate_episode] Queued={queued}, target_min={args.ensure_min}, will_generate={to_generate}", flush=True)

    if to_generate <= 0:
        print("[generate_episode] Queue already healthy; nothing to generate.", flush=True)
        return 0

    existing_slugs, existing_topics = load_existing_topics_and_slugs()
    for _ in range(to_generate):
        generate_one(existing_slugs, existing_topics, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
