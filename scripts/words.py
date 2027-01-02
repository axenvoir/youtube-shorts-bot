"""Word and line timings: local Whisper hears the narration, the script supplies the spelling."""
from __future__ import annotations

import subprocess
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

from common import normalize
from voice import LEAD_SECONDS, OUTRO_SECONDS

WHISPER_MODEL = "small"


def transcribe(wav: Path) -> list[tuple[str, float, float]]:
    from faster_whisper import WhisperModel

    # Decode with ffmpeg: faster-whisper's own file reader breaks with some PyAV versions.
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        check=True, capture_output=True,
    ).stdout
    model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(np.frombuffer(raw, dtype=np.float32), language="tr", word_timestamps=True)
    return [(w.word, w.start, w.end) for s in segments for w in s.words]


def align(script_words: list[str], heard: list[tuple[str, float, float]], start: float, end: float):
    """Give every script word a (start, end). Words Whisper missed share the gap between neighbours."""
    a = [normalize(w) for w in script_words]
    b = [normalize(h[0]) for h in heard]
    times: list[tuple[float, float] | None] = [None] * len(a)
    for block in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(block.size):
            times[block.a + k] = heard[block.b + k][1:]

    i = 0
    while i < len(a):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(a) and times[j] is None:
            j += 1
        low = times[i - 1][1] if i else start
        high = times[j][0] if j < len(a) else end
        high = max(high, low + 0.05 * (j - i))
        total = sum(max(1, len(w)) for w in a[i:j])
        cursor = low
        for k in range(i, j):
            span = (high - low) * max(1, len(a[k])) / total
            times[k] = (cursor, cursor + span * 0.9)
            cursor += span
        i = j
    return times


def time_script(lines: list[str], wav: Path, duration: float) -> tuple[list[dict], list[dict]]:
    """Return (words, lines) with timings in seconds."""
    tokens = [(word, i) for i, line in enumerate(lines) for word in line.split() if normalize(word)]
    try:
        heard = transcribe(wav)
    except Exception as exc:  # timings degrade to an even spread instead of losing the episode
        print(f"[words] Whisper unavailable ({exc}); spreading words evenly", flush=True)
        heard = []
    times = align([w for w, _ in tokens], heard, LEAD_SECONDS, duration - OUTRO_SECONDS)
    words = [
        {"text": word, "line": line, "start": round(s, 3), "end": round(max(e, s + 0.05), 3)}
        for (word, line), (s, e) in zip(tokens, times)
    ]
    timed_lines = []
    for i, line in enumerate(lines):
        own = [w for w in words if w["line"] == i]
        timed_lines.append({"text": line, "start": own[0]["start"], "end": own[-1]["end"]})
    print(f"[words] {len(words)} words timed (Whisper heard {len(heard)})", flush=True)
    return words, timed_lines
