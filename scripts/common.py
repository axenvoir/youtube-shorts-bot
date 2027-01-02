"""Shared paths, JSON helpers and the Gemini client."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_FILE = ROOT / "TOPICS_QUEUE.json"
LOG_FILE = ROOT / "TOPIC_LOG.md"
EPISODES_DIR = ROOT / "episodes"
PREVIEWS_DIR = ROOT / "previews"
BUILD_DIR = ROOT / "build"

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GEMINI_TEXT_MODELS = (
    "gemini-3-flash-preview",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


def normalize(text: str) -> str:
    """Case- and punctuation-insensitive form, safe for Turkish dotted/dotless I."""
    return re.sub(r"[\W_]+", " ", text.replace("İ", "i").replace("I", "ı").lower()).strip()


def post_json(url: str, payload: dict, headers: dict[str, str], timeout: int = 120) -> bytes:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "youtube-shorts-bot", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def gemini_request(model: str, payload: dict, timeout: int = 120) -> list[dict]:
    """Return the content parts of the first candidate."""
    body = post_json(
        GEMINI_URL.format(model=model), payload, {"x-goog-api-key": env("GEMINI_API_KEY")}, timeout
    )
    return json.loads(body)["candidates"][0]["content"]["parts"]


def gemini_text(parts: list[dict], *, system: str = "", temperature: float = 0.4, as_json: bool = False) -> str:
    """Ask Gemini for text, falling through the model list when one is unavailable."""
    if not env("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set")
    config: dict = {"temperature": temperature, "maxOutputTokens": 60000}
    if as_json:
        config["responseMimeType"] = "application/json"
    payload: dict = {"contents": [{"role": "user", "parts": parts}], "generationConfig": config}
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}

    errors = []
    for model in GEMINI_TEXT_MODELS:
        try:
            text = "".join(p.get("text", "") for p in gemini_request(model, payload) if not p.get("thought"))
            if text.strip():
                return text.strip()
            errors.append(f"{model}: empty response")
        except Exception as exc:  # any failure means "try the next model"
            errors.append(f"{model}: {exc}")
    raise RuntimeError("All Gemini models failed: " + " | ".join(errors))


def strip_code_fence(text: str) -> str:
    match = re.search(r"```[a-zA-Z]*\s*\n(.*?)```", text, re.S)
    return (match.group(1) if match else text).strip()
