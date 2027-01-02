#!/usr/bin/env python3
"""Produce the next queued Turkish science Short and upload it to YouTube for approval."""
from __future__ import annotations

import datetime as dt
import shutil
import sys
import traceback
from pathlib import Path

import mix
import render_video
import upload_youtube
import voice
import words
from common import BUILD_DIR, EPISODES_DIR, LOG_FILE, PREVIEWS_DIR, QUEUE_FILE, env, normalize, read_json, write_json
from generate_episode import refill_queue

MAX_CANDIDATES = 2  # episodes to try in one run when production fails


def uploaded_topics() -> set[str]:
    rows = (line.split("|") for line in LOG_FILE.read_text(encoding="utf-8").splitlines() if "youtube.com/watch" in line)
    return {normalize(row[2]) for row in rows if len(row) > 2}


def produce(slug: str) -> tuple[Path, dict, list[str]]:
    episode = read_json(EPISODES_DIR / f"{slug}.json")
    work_dir = BUILD_DIR / slug
    shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True)

    narration, soundtrack, final = (work_dir / n for n in ("narration.wav", "soundtrack.wav", f"{slug}.mp4"))
    duration = voice.synthesize(episode["lines"], narration)
    timed_words, timed_lines = words.time_script(episode["lines"], narration, duration)
    mix.mix(narration, timed_lines, soundtrack, slug=slug, theme=episode["theme"])
    silent, remarks = render_video.render_scene(episode, timed_words, timed_lines, duration, work_dir)
    render_video.mux(silent, soundtrack, final)
    PREVIEWS_DIR.mkdir(exist_ok=True)
    shutil.copy(work_dir / "contact_sheet.jpg", PREVIEWS_DIR / f"{slug}.jpg")
    print(f"[run] Rendered {final} ({final.stat().st_size / 1e6:.1f} MB)", flush=True)
    return final, episode, remarks


def approval_note(video_id: str, episode: dict, remarks: list[str]) -> str:
    """Checklist for the person who publishes the video."""
    warnings = "\n".join(f"- [ ] ⚠️ {' '.join(r.split())}" for r in remarks) or "Otomatik inceleme açık kusur bulmadı."
    lines = "\n".join(f"{i}. {line}" for i, line in enumerate(episode["lines"], 1))
    return f"""## Onay bekliyor: {episode["title"]}

**[YouTube Studio'da aç](https://studio.youtube.com/video/{video_id}/edit)** → izle → Görünürlük: **Herkese açık** → Kaydet

### Özellikle bak
{warnings}

### Her videoda
- [ ] Bilgiler ve sayılar doğru
- [ ] Altyazılar sesle uyumlu, yazım hatası yok
- [ ] Her sahne anlatılan şeyi gösteriyor
- [ ] Başlık videonun gerçekten anlattığı şey

Beğenmediysen Studio'dan sil; konu yeniden üretilmez.

### Metin
{lines}

Kaynaklar: {", ".join(episode["sources"])}
"""


def main() -> int:
    skip_upload = env("SKIP_UPLOAD").lower() in ("1", "true", "yes")

    refill_queue(int(env("AUTO_QUEUE_MIN", "3")))

    data = read_json(QUEUE_FILE)
    done = uploaded_topics()
    for item in data["queue"]:
        if item["status"] == "queued" and normalize(item["topic"]) in done:
            item["status"] = "uploaded"
    candidates = [item for item in data["queue"] if item["status"] == "queued"][:MAX_CANDIDATES]
    if slug := env("EPISODE_SLUG"):
        candidates = [item for item in data["queue"] if item["slug"] == slug and item["status"] == "queued"]
    if not candidates:
        print("[run] No episode to produce: the queue is empty or EPISODE_SLUG is not in it.", file=sys.stderr)
        return 1

    for item in candidates:
        try:
            video, episode, remarks = produce(item["slug"])
            break
        except Exception:  # one bad episode must not stop the channel
            print(f"[run] Production failed: {item['slug']}", file=sys.stderr)
            traceback.print_exc()
    else:
        return 1

    if skip_upload:
        print(f"[run] Dry run, not uploaded: {video}")
        return 0

    video_id = upload_youtube.upload(video, episode)
    url = f"https://www.youtube.com/watch?v={video_id}"
    today = dt.date.today().isoformat()
    with LOG_FILE.open("a", encoding="utf-8") as log:
        log.write(f"| {today} | {item['topic']} | {item['title']} | Yüklendi (onay bekliyor) — {url} |\n")
    item.update(status="uploaded", youtube_url=url, uploaded_at=today)
    write_json(QUEUE_FILE, data)

    note = approval_note(video_id, episode, remarks)
    print(note, flush=True)
    if summary := env("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as file:
            file.write(note)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
