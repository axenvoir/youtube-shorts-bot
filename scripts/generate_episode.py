#!/usr/bin/env python3
"""Write new Turkish Shorts episodes with an LLM, fact-check them and add them to the queue."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher

from common import (
    EPISODES_DIR, LOG_FILE, QUEUE_FILE, env, gemini_text, normalize, post_json, read_json, strip_code_fence, write_json,
)

MAX_ATTEMPTS = 4
THEMES = {"space": "Uzay & Fizik", "animals": "Hayvanlar & Doğa", "engineering": "Mühendislik & Teknoloji"}

# Rotated so that episodes differ in structure, not only in topic.
STORY_FORMATS = (
    "SORUN ZİNCİRİ: bir sorun -> akıllı çözüm -> çözümün doğurduğu yeni sorun -> kesin çözüm.",
    "EFSANE AVCISI: herkesin inandığı yanlışla başla, neden mantıklı göründüğünü söyle, kanıtla çürüt, gerçeği göster.",
    "SANİYE SANİYE: tek bir olayı zaman damgalarıyla (ilk saniye, onuncu saniye, bir saat sonra) adım adım anlat.",
    "ÖLÇEK YOLCULUĞU: tanıdık bir nesneden başla, her satırda ölçeği büyüt veya küçült, şaşırtıcı bir uçta bitir.",
    "DEDEKTİF: çözülmesi gereken tuhaf bir gözlemle başla, iki yanlış ipucunu ele, gerçek nedeni sona sakla.",
    "GERÇEK OLAY: yaşanmış, belgelenmiş tek bir olayı (yer ve yıl vererek) anlat ve arkasındaki bilimi açıkla.",
    "DÜELLO: iki canlıyı, makineyi veya gezegeni aynı görevde karşılaştır; kazananı ve nedenini en sonda açıkla.",
)

SYSTEM_PROMPT = """Sen Türkçe bir 2D animasyon bilim Shorts kanalının baş senaristisin. İnsan vücudu, hastalık ve sağlık konuları yasak.

YAZIM:
- İlk cümle en fazla 10 kelimelik bir olay veya görüntüdür ("Çorbanın kenarı kaynıyor, ortası buz gibi."). Efsaneyi "bu bilgi yanlıştır" diye açıklayarak başlama. Selamlama, "Biliyor muydunuz" ve giriş cümlesi yok.
- Her cümle yeni bir bilgi verir ve bir sonrakini merak ettirir; hepsi çizilebilir, somut sahnelerdir.
- Son cümle tatmin edici bir sonuçtur ve mümkünse ilk cümleye bağlanır. "Yani" ile başlama.
- Sıradan bilgi tekrarı değil, izleyicinin başka yerde duymadığı bir açı veya karşılaştırma bul.

DOĞRULUK:
- Yalnızca emin olduğun, yaygın kabul gören bilgileri yaz. Emin olmadığın sayıyı yazma.
- Tartışmalı konularda "büyük ihtimalle", "bir teoriye göre" de. "En", "asla", "tamamen" gibi sözleri ancak kesinse kullan.
- "sources" konuyu gerçekten kapsayan kurum veya yayın adlarıdır; URL, makale adı veya DOI uydurma.

Yalnızca şu JSON'u döndür:
{
  "slug": "tr-kisa-ascii-slug",
  "topic": "Kısa konu başlığı",
  "title": "25-60 karakter, merak uyandıran ama videonun gerçekten yanıtladığı Türkçe başlık",
  "description": "2 kısa Türkçe cümle; kancayı farklı kelimelerle anlatır (en çok 350 karakter)",
  "hashtags": ["#shorts", "#bilim", "konuya özel 2-3 etiket"],
  "theme": "space | animals | engineering",
  "visual_hint": "One English sentence describing the 2D hero illustration",
  "sources": ["Kaynak 1", "Kaynak 2"],
  "lines": ["Seslendirilecek cümle", "..."]
}
"lines" 6-8 cümle, toplam 45-60 kelime (yaklaşık 25 saniye). Cümleler kısa ve konuşma dilinde. Sayıları yazıyla yaz ("yüz elli derece")."""

FACT_CHECK_PROMPT = """Sen titiz bir bilim editörüsün. Aşağıdaki Shorts metnindeki her iddiayı ve sayıyı tek tek denetle.
Yalnızca yanlış, yanıltıcı, kanıtsız veya aşırı abartılı olanları bildir; üslup yorumu yapma.
Yalnızca JSON döndür: {{"errors": ["Cümle 3: ... yanlış, doğrusu ..."]}} (hata yoksa boş liste).

{episode}"""


def known_topics() -> tuple[set[str], list[str]]:
    slugs = {path.stem for path in EPISODES_DIR.glob("*.json")}
    topics = [item["topic"] for item in read_json(QUEUE_FILE)["queue"]]
    for line in LOG_FILE.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 3 and cells[1][:2] == "20":
            topics.append(cells[2])
    return slugs, sorted(set(topics))


def ask_llm(prompt: str, system: str = "", temperature: float = 0.85) -> dict:
    """Gemini first, Groq as the free backup."""
    try:
        text = gemini_text([{"text": prompt}], system=system, temperature=temperature, as_json=True)
    except RuntimeError as exc:
        if not env("GROQ_API_KEY"):
            raise
        print(f"[generate] {exc}; trying Groq", flush=True)
        body = post_json(
            "https://api.groq.com/openai/v1/chat/completions",
            {
                "model": env("GROQ_MODEL", "llama-3.3-70b-versatile"),
                "temperature": temperature,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system or "Return JSON."}, {"role": "user", "content": prompt}],
            },
            {"Authorization": f"Bearer {env('GROQ_API_KEY')}"},
        )
        text = json.loads(body)["choices"][0]["message"]["content"]
    answer = json.loads(strip_code_fence(text))
    if not isinstance(answer, dict):
        raise ValueError("expected a JSON object")
    return answer


def validate(episode: dict) -> list[str]:
    """Check the shape of an episode file."""
    errors = []
    for key in ("title", "topic", "description", "visual_hint"):
        if not isinstance(episode.get(key), str) or not episode[key].strip():
            errors.append(f"{key}: missing")
    for key in ("hashtags", "sources", "lines"):
        value = episode.get(key)
        if not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
            errors.append(f"{key}: must be a non-empty list of strings")
    if episode.get("theme") not in THEMES:
        errors.append(f"theme: must be one of {', '.join(THEMES)}")
    if errors:
        return errors
    if not 18 <= len(episode["title"]) <= 68:
        errors.append(f"title: {len(episode['title'])} characters, expected 25-60")
    if not 6 <= len(episode["lines"]) <= 8:
        errors.append(f"lines: {len(episode['lines'])} sentences, expected 6-8")
    word_count = sum(len(line.split()) for line in episode["lines"])
    if not 40 <= word_count <= 68:
        errors.append(f"lines: {word_count} words, expected 45-60")
    if (hook := len(episode["lines"][0].split())) > 12:
        errors.append(f"lines: the first sentence has {hook} words, expected at most 10")
    if episode["lines"][-1].startswith("Yani"):
        errors.append('lines: the last sentence must not start with "Yani"')
    return errors


def duplicate_errors(slug: str, topic: str, slugs: set[str], topics: list[str]) -> list[str]:
    errors = []
    if not re.fullmatch(r"tr(-[a-z0-9]+){1,7}", slug):
        errors.append(f"slug: invalid ({slug!r})")
    if slug in slugs:
        errors.append(f"slug: already used ({slug})")
    for known in topics:
        if SequenceMatcher(None, normalize(topic), normalize(known)).ratio() > 0.8:
            errors.append(f"topic: too similar to {known!r}")
            break
    return errors


def generate() -> dict:
    slugs, topics = known_topics()
    used = Counter(read_json(path)["theme"] for path in EPISODES_DIR.glob("*.json"))
    theme = min(THEMES, key=lambda t: used[t])
    story_format = STORY_FORMATS[len(slugs) % len(STORY_FORMATS)]
    brief = (
        f'Yeni bir bölüm yaz.\nKategori: {THEMES[theme]} (theme: "{theme}")\nAnlatı biçimi: {story_format}\n\n'
        "Bu konuları ve benzerlerini tekrar etme:\n" + "\n".join(f"- {t}" for t in topics)
    )
    errors: list[str] = []
    draft: dict = {}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        prompt = brief
        if errors:
            prompt += f"\n\nÖnceki taslak:\n{json.dumps(draft, ensure_ascii=False)}\n\nDüzeltilecek hatalar:\n- " + "\n- ".join(errors)
        try:
            draft = ask_llm(prompt, SYSTEM_PROMPT)
            slug = str(draft.pop("slug", "")).strip()
            errors = validate(draft) or duplicate_errors(slug, draft["topic"], slugs, topics)
            if not errors:
                check = FACT_CHECK_PROMPT.format(episode=json.dumps(draft, ensure_ascii=False))
                errors = [str(e) for e in ask_llm(check, temperature=0.1).get("errors", [])]
        except (ValueError, AttributeError) as exc:
            errors = [f"Invalid JSON: {exc}"]
        if not errors:
            return {"slug": slug, **draft}
        print(f"[generate] Attempt {attempt}/{MAX_ATTEMPTS} rejected: {errors}", flush=True)
    raise RuntimeError("No valid episode: " + "; ".join(errors))


def save(episode: dict) -> None:
    slug = episode["slug"]
    write_json(EPISODES_DIR / f"{slug}.json", {k: v for k, v in episode.items() if k != "slug"})
    data = read_json(QUEUE_FILE)
    data["queue"].append({"slug": slug, "topic": episode["topic"], "title": episode["title"], "status": "queued"})
    write_json(QUEUE_FILE, data)
    print(f"[generate] Queued {slug}: {episode['title']}", flush=True)


def refill_queue(minimum: int, max_new: int = 2) -> None:
    """Top up the queue. Failure is only logged: the remaining episodes can still be published."""
    queued = sum(item["status"] == "queued" for item in read_json(QUEUE_FILE)["queue"])
    for _ in range(min(max_new, minimum - queued)):
        try:
            save(generate())
        except Exception as exc:
            print(f"[generate] Refill failed: {exc}", file=sys.stderr, flush=True)
            return


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--dry-run", action="store_true", help="print the episode instead of saving it")
    args = parser.parse_args()
    for _ in range(args.count):
        episode = generate()
        print(json.dumps(episode, indent=2, ensure_ascii=False)) if args.dry_run else save(episode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
