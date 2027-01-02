"""Soundtrack: narration + ducked procedural music bed + soft effects on every beat, mastered for Shorts."""
from __future__ import annotations

import subprocess
import zlib
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

from common import normalize

SR = 48000
PROBLEM_STEMS = ("ama", "ancak", "fakat", "sorun", "kop", "tehlike", "çök", "bozul", "hata", "felaket", "patla")
SOLUTION_STEMS = ("çözüm", "kilit", "koru", "kurtar", "güven", "durdur", "denge", "sır")


def _db(x: float) -> float:
    return 10 ** (x / 20)


def _time(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * SR)) / SR


def _lowpass(x: np.ndarray, freq: float) -> np.ndarray:
    b, a = signal.butter(2, freq / (SR / 2), "low")
    return signal.lfilter(b, a, x)


def _decay(n: int, rate: float, attack: float = 0.004) -> np.ndarray:
    envelope = np.exp(-np.linspace(0, rate, n))
    rise = max(1, int(attack * SR))
    envelope[:rise] *= np.linspace(0, 1, rise)
    return envelope


def _sweep(f0: float, f1: float, seconds: float) -> np.ndarray:
    t = _time(seconds)
    return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (t / seconds)) / SR)


def _whoosh(rng: np.random.Generator) -> np.ndarray:
    noise = rng.standard_normal(int(0.38 * SR))
    k = np.sin(np.pi * np.linspace(0, 1, len(noise)))
    return (_lowpass(noise, 500) * (1 - k) + _lowpass(noise, 2200) * k) * k**1.5


def _pop() -> np.ndarray:
    x = _sweep(560, 240, 0.11)
    return _lowpass(x * _decay(len(x), 6), 3000)


def _thud() -> np.ndarray:
    t = _time(0.35)
    return np.sin(2 * np.pi * (70 + 40 * np.exp(-t * 30)) * t) * _decay(len(t), 7)


def _chime() -> np.ndarray:
    t = _time(0.5)
    return (np.sin(2 * np.pi * 880 * t) + 0.5 * np.sin(2 * np.pi * 1318.5 * t)) * _decay(len(t), 6)


def _bright_bed(n: int, pitch: float, tempo: float) -> np.ndarray:
    """Warm pad + plucked arpeggio over I-vi-IV-V."""
    bar = 240 / tempo
    chords = ((261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7))
    x = np.zeros(n + int((bar + 1) * SR))
    t, pluck_t = _time(bar), _time(0.5)
    swell = np.minimum(1, t / 0.4) * np.minimum(1, (bar - t) / 0.4)
    for b in range(int(n / SR / bar) + 1):
        chord = [f * pitch for f in chords[b % 4]]
        start = int(b * bar * SR)
        pad = sum(np.sin(np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * t) for f in chord)
        x[start:start + len(t)] += pad * swell * 0.10
        for k, note in enumerate((0, 1, 2, 1, 2, 0, 1, 2)):
            f = chord[note] * (2 if k % 4 == 2 else 1)
            at = start + int(k * bar / 8 * SR)
            pluck = np.sin(2 * np.pi * f * pluck_t) + 0.35 * np.sin(4 * np.pi * f * pluck_t)
            x[at:at + len(pluck_t)] += pluck * _decay(len(pluck_t), 7) * 0.12
    return _lowpass(x[:n], 3200)


def _tense_bed(n: int, pitch: float, tempo: float) -> np.ndarray:
    """Low drone + slow minor pulse."""
    t = np.arange(n) / SR
    x = sum(
        np.sin(2 * np.pi * f * pitch * t + np.sin(t * 0.3) * 0.5) * gain
        for f, gain in ((55, 0.5), (82.4, 0.3), (110, 0.2), (130.8, 0.12))
    )
    x *= 0.55 + 0.45 * np.sin(2 * np.pi * t / 8) ** 2
    x = np.concatenate([x, np.zeros(2 * SR)])
    ping_t, step = _time(1.2), 120 / tempo
    for k in range(int(n / SR / step) + 1):
        f = (220.0, 261.6, 196.0, 174.6)[(k // 2) % 4] * pitch
        ping = (np.sin(2 * np.pi * f * ping_t) + 0.3 * np.sin(4 * np.pi * f * ping_t)) * _decay(len(ping_t), 5)
        at = int(k * step * SR)
        x[at:at + len(ping)] += ping * 0.35
    return _lowpass(x[:n], 2200)


def _music(n: int, slug: str, theme: str) -> np.ndarray:
    """Key and tempo vary per episode so that the channel does not reuse one identical track."""
    seed = zlib.crc32(slug.encode())
    pitch = 2 ** ((seed % 8 - 4) / 12)
    x = _tense_bed(n, pitch, 78 + seed % 15) if theme == "space" else _bright_bed(n, pitch, 92 + seed % 21)
    fade = int(1.2 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)
    return x / (np.abs(x).max() + 1e-9)


def _has_stem(text: str, stems: tuple[str, ...]) -> bool:
    return any(word.startswith(stems) for word in normalize(text).split())


def mix(narration: Path, lines: list[dict], out_wav: Path, *, slug: str, theme: str) -> None:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(narration), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        check=True, capture_output=True,
    ).stdout
    voice = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    n = len(voice)
    voice = voice * _db(-19) / (np.sqrt(np.mean(voice**2)) + 1e-9)

    level = signal.lfilter([0.0005], [1, -0.9995], np.abs(voice))
    ducking = 1 - 0.55 * np.clip(3 * level / (level.max() + 1e-9), 0, 1)
    track = voice + _music(n, slug, theme) * ducking * _db(-24)

    def add(effect: np.ndarray, at: float, gain_db: float) -> None:
        start = max(0, int(at * SR))
        effect = effect[: max(0, n - start)]
        if len(effect):
            track[start:start + len(effect)] += effect / (np.abs(effect).max() + 1e-9) * _db(gain_db)

    rng = np.random.default_rng(11)
    for i, line in enumerate(lines):
        if i:
            add(_whoosh(rng), line["start"] - 0.20, -18)
        if _has_stem(line["text"], PROBLEM_STEMS):
            add(_thud(), line["start"] + 0.12, -12)
        elif _has_stem(line["text"], SOLUTION_STEMS):
            add(_chime(), line["start"] + 0.20, -19)
        else:
            add(_pop(), line["start"] + 0.12, -16)

    track *= _db(-3) / (np.abs(track).max() + 1e-9)
    dry = out_wav.with_suffix(".dry.wav")
    wavfile.write(dry, SR, (track * 32767).astype(np.int16))
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(dry), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-ac", "2", "-ar", str(SR), str(out_wav)],
        check=True,
    )
    dry.unlink()
