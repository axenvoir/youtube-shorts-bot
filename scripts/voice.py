"""Turkish narration: ElevenLabs (optional) -> Gemini TTS -> Edge TTS. Writes a mastered WAV."""
from __future__ import annotations

import asyncio
import base64
import json
import subprocess
import time
from pathlib import Path

from common import env, gemini_request, post_json

SAMPLE_RATE = 24000
LEAD_SECONDS = 0.20
OUTRO_SECONDS = 0.65

NARRATOR_PROMPT = (
    "Aşağıdaki Türkçe bilim Shorts metnini doğal, akıcı, merak uyandıran bir belgesel anlatıcısı "
    "gibi seslendir. Robotik olma, cümle aralarında doğal nefes ve vurgu kullan:\n\n"
)
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB"
MASTERING = (
    # Trim both ends, then warm EQ + gentle compression + loudness, then fixed lead-in and outro.
    f"{TRIM},areverse,{TRIM},areverse,"
    "highpass=f=75,"
    "equalizer=f=170:width_type=o:width=1.2:g=2.5,"
    "equalizer=f=3200:width_type=o:width=1.5:g=1.8,"
    "acompressor=threshold=-18dB:ratio=2.8:attack=10:release=120:makeup=2,"
    "loudnorm=I=-16:TP=-1.5:LRA=9,"
    f"adelay={int(LEAD_SECONDS * 1000)}:all=1,apad=pad_dur={OUTRO_SECONDS}"
)


def _elevenlabs(text: str, raw: Path) -> list[str]:
    voice_id = env("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB")
    raw.write_bytes(
        post_json(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.45, "similarity_boost": 0.80, "style": 0.35},
            },
            {"xi-api-key": env("ELEVENLABS_API_KEY"), "Accept": "audio/mpeg"},
        )
    )
    return []


def _gemini(text: str, raw: Path) -> list[str]:
    parts = gemini_request(
        env("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts"),
        {
            "contents": [{"parts": [{"text": NARRATOR_PROMPT + text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": env("GEMINI_TTS_VOICE", "Charon")}}
                },
            },
        },
    )
    audio = next((p["inlineData"]["data"] for p in parts if p.get("inlineData", {}).get("data")), "")
    if not audio:
        raise RuntimeError("Gemini TTS returned no audio")
    raw.write_bytes(base64.b64decode(audio))
    return ["-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", "1"]


def _edge(text: str, raw: Path) -> list[str]:
    import edge_tts

    voice = env("EDGE_TTS_VOICE", "tr-TR-EmelNeural")
    for attempt in range(1, 4):
        try:
            asyncio.run(edge_tts.Communicate(text, voice=voice, rate="+4%").save(str(raw)))
            return []
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * attempt)
    raise AssertionError("unreachable")


def audio_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


def synthesize(lines: list[str], out_wav: Path) -> float:
    """Narrate the script into out_wav and return its duration in seconds."""
    text = " ".join(lines)
    min_seconds = len(text.split()) / 5  # faster than 5 words/s means the audio was cut short
    engines = []
    if env("ELEVENLABS_API_KEY"):
        engines.append(("elevenlabs", _elevenlabs))
    if env("GEMINI_API_KEY"):
        engines.append(("gemini-tts", _gemini))
    engines.append(("edge-tts", _edge))

    raw = out_wav.with_suffix(".raw")
    errors = []
    for name, engine in engines:
        try:
            input_format = engine(text, raw)
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", *input_format, "-i", str(raw),
                 "-af", MASTERING, "-ac", "1", "-ar", str(SAMPLE_RATE), str(out_wav)],
                check=True,
            )
            duration = audio_duration(out_wav)
            if duration < min_seconds:
                raise RuntimeError(f"audio too short ({duration:.1f}s)")
            print(f"[voice] {name}: {duration:.2f}s", flush=True)
            return duration
        except Exception as exc:  # fall back to the next engine
            errors.append(f"{name}: {exc}")
            print(f"[voice] {name} failed: {exc}", flush=True)
        finally:
            raw.unlink(missing_ok=True)
    raise RuntimeError("All voice engines failed: " + " | ".join(errors))
