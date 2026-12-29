#!/usr/bin/env python3
"""Daily automated 2D Inside Out Short producer & YouTube uploader.

Reads TOPICS_QUEUE.json, auto-refills the queue via scripts/generate_episode.py
when remaining queued topics drop below AUTO_QUEUE_MIN (default: 3) and a free
LLM API key is configured, skips any topic already logged as published in
TOPIC_LOG.md, renders the next queued 2D episode via ai-antigravity-video-skill
(inside-out style), uploads it publicly via scripts/upload_youtube.py, and
records it in TOPIC_LOG.md.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".agents" / "skills" / "ai-antigravity-video-skill"
QUEUE_FILE = ROOT / "TOPICS_QUEUE.json"
LOG_FILE = ROOT / "TOPIC_LOG.md"
EPISODES_DIR = ROOT / "episodes"
PRIVACY = os.environ.get("YOUTUBE_PRIVACY", "public")
AUTO_QUEUE_MIN = int(os.environ.get("AUTO_QUEUE_MIN", "3"))


def run(cmd: list[str], cwd: Path | None = None, capture: bool = False) -> subprocess.CompletedProcess:
    print(f"$ {' '.join(cmd)}", flush=True)
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        check=True,
        text=True,
        capture_output=capture,
    )


def already_published_topics() -> set[str]:
    if not LOG_FILE.exists():
        return set()
    published = set()
    for line in LOG_FILE.read_text(encoding="utf-8").splitlines():
        if "youtube.com/watch" in line or "Yayınlandı" in line:
            parts = [p.strip().lower() for p in line.split("|")]
            if len(parts) >= 3 and parts[2]:
                published.add(parts[2])
    return published


def write_metadata_txt(path: Path, title: str, description: str, hashtags: str) -> None:
    content = (
        f"Title:\n{title}\n\n"
        f"Description:\n{description}\n\n"
        f"Hashtags:\n{hashtags}\n"
    )
    path.write_text(content, encoding="utf-8")


def append_topic_log(topic: str, title: str, status_text: str) -> None:
    today = dt.date.today().isoformat()
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"| {today} | {topic} | {title} | {status_text} |\n")


def has_llm_key() -> bool:
    return any(
        os.environ.get(k, "").strip()
        for k in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY")
    )


def maybe_refill_queue(queued_count: int) -> None:
    generator = ROOT / "scripts" / "generate_episode.py"
    if not generator.is_file() or AUTO_QUEUE_MIN <= 0:
        return
    if queued_count >= AUTO_QUEUE_MIN:
        return
    if not has_llm_key():
        print(
            f"[run_daily] Queue low ({queued_count} left), but no LLM API key is set. Skipping auto-refill.",
            flush=True,
        )
        return
    try:
        run(
            [
                sys.executable,
                str(generator),
                "--ensure-min",
                str(AUTO_QUEUE_MIN),
                "--max-new",
                "2",
            ],
            cwd=ROOT,
        )
    except subprocess.CalledProcessError as exc:
        if queued_count > 0:
            print(
                f"[run_daily] WARNING: Auto-refill failed ({exc}), continuing with remaining {queued_count} queued episode(s).",
                file=sys.stderr,
                flush=True,
            )
        else:
            raise


def produce_and_upload(item: dict) -> str:
    slug = item["slug"]
    topic = item["topic"]
    title = item["title"]
    py_wrapper = str(SKILL / "scripts" / "py")
    new_video_sh = str(SKILL / "scripts" / "new_video.sh")

    proj_dir = Path.home() / "faceless-shorts" / slug
    if proj_dir.exists():
        shutil.rmtree(proj_dir)

    run(["bash", new_video_sh, "inside-out", slug], cwd=ROOT)

    ep_dir = EPISODES_DIR / slug
    if ep_dir.is_dir():
        if (ep_dir / "script.json").is_file():
            shutil.copy2(ep_dir / "script.json", proj_dir / "script.json")
        if (ep_dir / "shots.js").is_file():
            shutil.copy2(ep_dir / "shots.js", proj_dir / "src" / "shots.js")
    elif item.get("template") != "inside-out-example":
        raise RuntimeError(f"Episode folder missing for '{slug}': {ep_dir}")

    # Voice, word timestamps, check, cues, audio mix, full 2D MP4 render
    run([py_wrapper, str(SKILL / "scripts" / "voice.py"), "."], cwd=proj_dir)
    run([py_wrapper, str(SKILL / "scripts" / "words.py"), "."], cwd=proj_dir)
    run(["node", "tools/capture.mjs", "check"], cwd=proj_dir)
    run(["node", "tools/capture.mjs", "cues"], cwd=proj_dir)
    run([py_wrapper, "tools/mix.py", "."], cwd=proj_dir)

    out_mp4 = proj_dir / "renders" / f"{slug}.mp4"
    out_txt = proj_dir / "renders" / f"{slug}.txt"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    run(["node", "tools/capture.mjs", "video", f"renders/{slug}.mp4"], cwd=proj_dir)

    if ep_dir.is_dir() and (ep_dir / "metadata.txt").is_file():
        shutil.copy2(ep_dir / "metadata.txt", out_txt)
    else:
        write_metadata_txt(
            out_txt,
            title=title,
            description=item.get("description", topic),
            hashtags=item.get("hashtags", "#shorts #humanbody #science #whathappensif #biology"),
        )

    try:
        proc = run(
            [
                sys.executable,
                str(ROOT / "scripts" / "upload_youtube.py"),
                "--video",
                str(out_mp4),
                "--metadata",
                str(out_txt),
                "--privacy",
                PRIVACY,
            ],
            cwd=ROOT,
            capture=True,
        )
    except subprocess.CalledProcessError as exc:
        if exc.stdout:
            print(exc.stdout, flush=True)
        if exc.stderr:
            print(exc.stderr, file=sys.stderr, flush=True)
        raise
    print(proc.stdout, flush=True)
    match = re.search(r"url=(\S+)", proc.stdout)
    return match.group(1) if match else "uploaded"


def main() -> int:
    data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    published = already_published_topics()

    # Sync any already-logged topics first
    for item in data.get("queue", []):
        if item.get("status") == "queued" and item["topic"].strip().lower() in published:
            item["status"] = "published"

    queued_count = sum(1 for item in data.get("queue", []) if item.get("status") == "queued")
    if queued_count < AUTO_QUEUE_MIN:
        QUEUE_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        maybe_refill_queue(queued_count)
        data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))

    target = None
    for item in data.get("queue", []):
        if item.get("status") != "queued":
            continue
        if item["topic"].strip().lower() in published:
            item["status"] = "published"
            continue
        target = item
        break

    if not target:
        print("No queued topics left to produce. Add GEMINI_API_KEY or new episodes to TOPICS_QUEUE.json.", flush=True)
        return 0

    url = produce_and_upload(target)
    target["status"] = "published"
    target["youtube_url"] = url
    target["published_at"] = dt.date.today().isoformat()

    QUEUE_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    append_topic_log(target["topic"], target["title"], f"Yayınlandı ({PRIVACY}) — {url}")
    print(f"DONE: {target['slug']} -> {url}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
