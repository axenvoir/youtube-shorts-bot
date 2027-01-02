#!/usr/bin/env python3
"""Produce the next queued Turkish science Short and publish it to YouTube."""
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
from common import BUILD_DIR, EPISODES_DIR, LOG_FILE, QUEUE_FILE, env, normalize, read_json, write_json
from generate_episode import refill_queue

MAX_CANDIDATES = 2  # episodes to try in one run when production fails


def published_topics() -> set[str]:
    rows = (line.split("|") for line in LOG_FILE.read_text(encoding="utf-8").splitlines() if "youtube.com/watch" in line)
    return {normalize(row[2]) for row in rows if len(row) > 2}


def produce(slug: str) -> tuple[Path, dict]:
    episode = read_json(EPISODES_DIR / f"{slug}.json")
    work_dir = BUILD_DIR / slug
    shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True)

    narration, soundtrack, final = (work_dir / n for n in ("narration.wav", "soundtrack.wav", f"{slug}.mp4"))
    duration = voice.synthesize(episode["lines"], narration)
    timed_words, timed_lines = words.time_script(episode["lines"], narration, duration)
    mix.mix(narration, timed_lines, soundtrack, slug=slug, theme=episode["theme"])
    silent = render_video.render_scene(episode, timed_words, timed_lines, duration, work_dir)
    render_video.mux(silent, soundtrack, final)
    print(f"[run] Rendered {final} ({final.stat().st_size / 1e6:.1f} MB)", flush=True)
    return final, episode


def main() -> int:
    privacy = env("YOUTUBE_PRIVACY", "public")
    skip_upload = env("SKIP_UPLOAD").lower() in ("1", "true", "yes")

    refill_queue(int(env("AUTO_QUEUE_MIN", "3")))

    data = read_json(QUEUE_FILE)
    done = published_topics()
    for item in data["queue"]:
        if item["status"] == "queued" and normalize(item["topic"]) in done:
            item["status"] = "published"
    candidates = [item for item in data["queue"] if item["status"] == "queued"][:MAX_CANDIDATES]
    if not candidates:
        print("[run] The queue is empty: set GEMINI_API_KEY or add episodes.", file=sys.stderr)
        return 1

    for item in candidates:
        try:
            video, episode = produce(item["slug"])
            break
        except Exception:  # one bad episode must not stop the channel
            print(f"[run] Production failed: {item['slug']}", file=sys.stderr)
            traceback.print_exc()
    else:
        return 1

    if skip_upload:
        print(f"[run] Dry run, not uploaded: {video}")
        return 0

    url = upload_youtube.upload(video, episode, privacy)
    today = dt.date.today().isoformat()
    with LOG_FILE.open("a", encoding="utf-8") as log:
        log.write(f"| {today} | {item['topic']} | {item['title']} | Yayınlandı ({privacy}) — {url} |\n")
    item.update(status="published", youtube_url=url, published_at=today)
    write_json(QUEUE_FILE, data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
