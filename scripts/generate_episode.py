#!/usr/bin/env python3
"""Automatic Turkish YouTube Shorts episode generator for axenvoir/youtube-shorts-bot.

Generates Problem -> Solution -> New Problem -> Solution Turkish 2D science Shorts
strictly across 3 pillars: (1) Uzay & Fizik, (2) Hayvanlar & Doğa, (3) Mühendislik & Teknoloji.
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_FILE = ROOT / "TOPICS_QUEUE.json"
LOG_FILE = ROOT / "TOPIC_LOG.md"
EPISODES_DIR = ROOT / "episodes"

GEMINI_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-2.5-flash-lite",
]
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
USER_AGENT = "youtube-shorts-bot/studio-2d"

SYSTEM_PROMPT = """Sen Türkiye'nin en yüksek izlenme ve elde tutma oranına sahip 2D animasyon bilim/mühendislik YouTube Shorts kanalının baş senaristisin.
Kanal SADECE 3 ana kategoride dönüşümlü içerik üretir: (1) Uzay & Fizik, (2) Hayvanlar & Doğa, (3) Mühendislik & Teknoloji. ASLA insan vücudu, organ, hastalık veya sağlık konusu üretme.

HİKÂYE YAPISI (ZORUNLU — SORUN -> ÇÖZÜM -> YENİ SORUN -> ÇÖZÜM ZİNCİRİ):
Düz ansiklopedi bilgisi yazma! İzleyiciyi 8 satır boyunca merakla kilitleyen bir gerilim-çözüm zinciri kur:
- Satır 0 (Kanca / Kurulum): Somut, görsel bir sahneyle başla (örn: "Sekiz civciv, bir kutu; yuva hazır sanırsın." veya "Dev bir baraj kurmak kolay görünür."). ASLA "Merhaba", "Biliyor muydunuz" deme.
- Satır 1 (1. Sorun): İlk beklenmedik kriz patlar ("Ama ilk gece...").
- Satır 2 (1. Çözüm): Akıllı, görsel olarak çizilebilir mühendislik/doğa çözümü devreye girer.
- Satır 3 (2. Sorun / Kırılma): Bu çözüm yeni ve daha şaşırtıcı bir sorun doğurur ("Fakat bu sefer...").
- Satır 4 (2. Çözüm): İkinci somut mekanizma veya uyum devreye girer (somut metrik sayı ver: °C, km/s, cm, bar).
- Satır 5 (3. Sorun veya Zirve): En kritik test/uç nokta yaşanır.
- Satır 6 (Nihai Çözüm): Kesin çözüm sistemi tamamlar.
- Satır 7 (Kapanış / Döngü): Güçlü, tatmin edici 1 cümlelik sonuç.

SADECE tek bir geçerli JSON nesnesi döndür (markdown kod bloğu veya açıklama ekleme):
{
  "slug": "tr-kebab-case-ascii-slug",
  "topic": "Kısa konu başlığı",
  "title": "25-60 karakter arası merak uyandıran Türkçe başlık",
  "description": "2 kısa sürükleyici Türkçe paragraf (toplam 350 karakter altı).",
  "hashtags": "#shorts #bilim #mühendislik #animasyon #merak",
  "visual_theme": "space | animals | engineering",
  "visual_hint": "Short English 2D cel-shaded visual description",
  "sources": ["Güvenilir kaynak 1", "Güvenilir kaynak 2"],
  "lines": [
    { "text": "Konuşulan Türkçe cümle...", "caps": "Kısa *kanca | iki *kelime" }
  ],
  "shots_js": "// full ES module code for src/shots.js"
}

KESİN KURALLAR:
1. "lines" içinde TAM OLARAK 8 nesne olsun; toplam kelime sayısı 65-105 kelime arası (~34-40 saniye).
2. Her "caps" dizesinde `|` ile ayrılmış 1-3 kelimelik parçalar ve vurgulu kelimenin başında `*` olsun.
3. "slug" sadece küçük ASCII harf, rakam ve tire içersin (`tr-` ile başlasın, 5-34 karakter).
4. shots_js geçerli ES modülü olsun (`export function buildShots()` içersin).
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
    slug_list = ", ".join(sorted(existing_slugs)) or "(yok)"
    topic_list = "\n".join(f"- {t}" for t in sorted(existing_topics)) or "- (yok)"
    return (
        "SADECE 3 ana kategoriden (Uzay & Fizik, Hayvanlar & Doğa, Mühendislik & Teknoloji — insan vücudu/sağlık KESİNLİKLE YASAK) "
        "Sorun -> Çözüm -> Yeni Sorun -> Çözüm zinciriyle YEPYENİ bir Türkçe 2D animasyon Shorts bölümü üret.\n\n"
        f"Mevcut slug'ları tekrar etme:\n{slug_list}\n\n"
        f"Mevcut konuları tekrar etme:\n{topic_list}\n\n"
        "Sadece ham JSON döndür."
    )


def call_gemini(user_prompt: str, api_key: str) -> str:
    payload = json.dumps(
        {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.85,
                "responseMimeType": "application/json",
            },
        }
    ).encode("utf-8")
    last_err = ""
    for model in GEMINI_MODELS:
        try:
            conn = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=90)
            path = f"/v1beta/models/{model}:generateContent?key={api_key.strip()}"
            conn.request(
                "POST",
                path,
                body=payload,
                headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
            )
            resp = conn.getresponse()
            body = resp.read().decode("utf-8", errors="replace")
            conn.close()
            if resp.status != 200:
                last_err = f"{model} HTTP {resp.status}"
                continue
            res = json.loads(body)
            parts = res["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except Exception as exc:
            last_err = f"{model}: {exc}"
    raise RuntimeError(f"All Gemini models failed: {last_err}")


def call_groq(user_prompt: str, api_key: str) -> str:
    payload = json.dumps(
        {
            "model": GROQ_MODEL,
            "temperature": 0.85,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        }
    ).encode("utf-8")
    conn = http.client.HTTPSConnection("api.groq.com", timeout=90)
    conn.request(
        "POST",
        "/openai/v1/chat/completions",
        body=payload,
        headers={
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    resp = conn.getresponse()
    body = resp.read().decode("utf-8", errors="replace")
    conn.close()
    if resp.status != 200:
        raise RuntimeError(f"Groq HTTP {resp.status}: {body[:300]}")
    return json.loads(body)["choices"][0]["message"]["content"]


def call_any_provider(user_prompt: str) -> tuple[str, str]:
    providers = []
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gemini_key:
        providers.append(("gemini", lambda: call_gemini(user_prompt, gemini_key)))
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        providers.append((f"groq:{GROQ_MODEL}", lambda: call_groq(user_prompt, groq_key)))
    if not providers:
        raise RuntimeError("No LLM API key configured.")
    errors = []
    for name, fn in providers:
        try:
            print(f"[generate_episode] Requesting Problem->Solution episode from {name}...", flush=True)
            return name, fn()
        except Exception as exc:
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
    for key in ("slug", "topic", "title", "description", "hashtags", "sources", "lines", "shots_js"):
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
    if not (18 <= len(title) <= 68):
        errs.append(f"Title length out of range ({len(title)}): {title!r}")
    lines = ep["lines"]
    if not isinstance(lines, list) or not (6 <= len(lines) <= 10):
        errs.append(f"Expected 6-10 lines, got {len(lines) if isinstance(lines, list) else 0}")
    else:
        total_words = 0
        for idx, line in enumerate(lines):
            if not isinstance(line, dict) or not line.get("text") or not line.get("caps"):
                errs.append(f"Line {idx} missing text or caps")
                continue
            total_words += len(str(line["text"]).split())
            if "*" not in str(line["caps"]):
                errs.append(f"Line {idx} caps missing * highlight")
        if not (50 <= total_words <= 135):
            errs.append(f"Word count out of range: {total_words}")
    shots_js = str(ep["shots_js"])
    if "export function buildShots()" not in shots_js:
        errs.append("shots_js missing export function buildShots()")
    node_bin = shutil.which("node")
    if node_bin:
        res = subprocess.run([node_bin, "--input-type=module", "--check"], input=shots_js, text=True, capture_output=True)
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
        "lang": "tr",
        "voice": "tr-TR-AhmetNeural",
        "speed": 1.08,
        "lead": 0.20,
        "outro": 0.65,
        "gap": 0.12,
        "music": "bed",
        "visual_theme": str(ep.get("visual_theme", "engineering")).strip().lower(),
        "visual_hint": str(ep.get("visual_hint", ep["title"])).strip(),
        "sources": sources,
        "lines": [{"text": str(l["text"]).strip(), "caps": str(l["caps"]).strip()} for l in ep["lines"]],
    }
    (ep_dir / "script.json").write_text(json.dumps(script_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ep_dir / "shots.js").write_text(str(ep["shots_js"]).strip() + "\n", encoding="utf-8")
    queue_data = json.loads(QUEUE_FILE.read_text(encoding="utf-8")) if QUEUE_FILE.exists() else {"queue": []}
    queue_data.setdefault("queue", []).append({
        "slug": slug,
        "topic": ep["topic"].strip(),
        "title": ep["title"].strip(),
        "status": "queued",
    })
    QUEUE_FILE.write_text(json.dumps(queue_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ep_dir


def generate_one(existing_slugs: set[str], existing_topics: set[str], dry_run: bool = False) -> dict:
    last_errors: list[str] = []
    for attempt in range(1, 4):
        prompt = build_user_prompt(existing_slugs, existing_topics)
        if last_errors:
            prompt += "\n\nÖnceki denemedeki hataları düzelt:\n- " + "\n- ".join(last_errors)
        provider, raw = call_any_provider(prompt)
        try:
            ep = json.loads(strip_code_fences(raw))
        except json.JSONDecodeError as exc:
            last_errors = [f"Invalid JSON from {provider}: {exc}"]
            continue
        errs = validate_episode(ep, existing_slugs, existing_topics)
        if errs:
            last_errors = errs
            continue
        slug = ep["slug"].strip().lower()
        existing_slugs.add(slug)
        existing_topics.add(ep["topic"].strip().lower())
        if not dry_run:
            ep_dir = save_episode(ep)
            print(f"[generate_episode] Saved {slug} -> {ep_dir} (via {provider})", flush=True)
        return ep
    raise RuntimeError(f"Failed to generate valid Turkish episode after 3 attempts: {last_errors}")


def count_queued() -> int:
    if not QUEUE_FILE.exists():
        return 0
    data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    return sum(1 for item in data.get("queue", []) if item.get("status") == "queued")


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-generate Turkish 2D YouTube Shorts episodes")
    parser.add_argument("--count", type=int, default=0)
    parser.add_argument("--ensure-min", type=int, default=0)
    parser.add_argument("--max-new", type=int, default=2)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    to_generate = args.count
    if args.ensure_min > 0:
        queued = count_queued()
        needed = max(0, args.ensure_min - queued)
        to_generate = min(needed, max(1, args.max_new)) if needed > 0 else 0
    if to_generate <= 0:
        return 0
    existing_slugs, existing_topics = load_existing_topics_and_slugs()
    for _ in range(to_generate):
        generate_one(existing_slugs, existing_topics, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
