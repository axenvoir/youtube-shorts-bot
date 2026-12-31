"""Narration with automatic best-available studio voice:
1. Gemini 2.5 Flash Preview TTS (GEMINI_API_KEY — free, natural Turkish documentary narrator)
2. ElevenLabs Multilingual v2 (ELEVENLABS_API_KEY — optional ultra-realistic voice)
3. Microsoft Edge Neural TTS (tr-TR-EmelNeural / tr-TR-AhmetNeural, free fallback, tuned natural rate/pitch)
4. Kokoro-82M (English fallback)

All outputs receive subtle FFmpeg studio broadcast mastering (warmth + clarity + loudness normalization).
"""
import argparse, asyncio, base64, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path
import numpy as np
from scipy.io import wavfile

HOME = Path(os.environ.get('FACELESS_HOME', Path.home() / '.faceless-shorts'))
KDIR = HOME / 'kokoro'
FILES = {
    'kokoro-v1.0.onnx': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx',
    'voices-v1.0.bin': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin',
}
SR = 24000
USER_AGENT = "youtube-shorts-bot/1.0 (+https://github.com/axenvoir/youtube-shorts-bot)"


def ensure_models():
    KDIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        p = KDIR / name
        if p.exists() and p.stat().st_size > 1_000_000:
            continue
        print(f'downloading {name} (once)...', flush=True)
        tmp = p.with_suffix('.part')
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(p)


def trim(x, thr=0.008):
    idx = np.where(np.abs(x) > thr)[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(0.015 * SR))
    b = min(len(x), idx[-1] + int(0.04 * SR))
    return x[a:b]


def silences(x, thr=0.012, min_len=0.06):
    hop = int(0.01 * SR)
    n = len(x) // hop
    if n <= 0:
        return []
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    peak = np.abs(x).max()
    if peak <= 1e-9:
        return []
    quiet = rms < thr * peak
    out, st = [], None
    for f, q in enumerate(quiet):
        if q and st is None:
            st = f
        if (not q or f == n - 1) and st is not None:
            if (f - st) * 0.01 >= min_len:
                out.append((st * 0.01, f * 0.01))
            st = None
    return out


def master_wav_inplace(wav_path: Path) -> None:
    """Apply subtle broadcast-studio mastering (warm EQ + gentle compression + -14 LUFS loudness)."""
    tmp_out = wav_path.with_suffix('.master.wav')
    af = (
        "highpass=f=75,"
        "equalizer=f=170:width_type=o:width=1.2:g=2.5,"
        "equalizer=f=3200:width_type=o:width=1.5:g=1.8,"
        "acompressor=threshold=-18dB:ratio=2.8:attack=10:release=120:makeup=2,"
        "loudnorm=I=-14:TP=-1.5:LRA=9"
    )
    try:
        subprocess.run(
            ['ffmpeg', '-v', 'error', '-y', '-i', str(wav_path), '-af', af, '-ac', '1', '-ar', str(SR), str(tmp_out)],
            check=True,
        )
        if tmp_out.is_file() and tmp_out.stat().st_size > 4000:
            tmp_out.replace(wav_path)
    except Exception as exc:
        print(f"[voice.py] Studio mastering skipped: {exc}", file=sys.stderr, flush=True)
        if tmp_out.exists():
            tmp_out.unlink()


def synth_gemini_tts(full_text: str, api_key: str) -> np.ndarray:
    """Synthesize full script in 1 call via Gemini 2.5 Flash Preview TTS (24kHz 16-bit PCM)."""
    voice_name = os.environ.get("GEMINI_TTS_VOICE", "Charon").strip() or "Charon"
    model = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key.strip()}"
    prompt = (
        "Aşağıdaki Türkçe bilim Shorts metnini doğal, akıcı, merak uyandıran bir belgesel anlatıcısı "
        "gibi seslendir. Robotik olma, cümle aralarında doğal nefes ve vurgu kullan:\n\n"
        f"{full_text}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice_name}
                }
            },
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    parts = res.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    b64_audio = ""
    for part in parts:
        inline = part.get("inlineData") or {}
        if inline.get("data"):
            b64_audio = inline["data"]
            break
    if not b64_audio:
        raise RuntimeError(f"Gemini TTS returned no audio data: {str(res)[:300]}")
    pcm_bytes = base64.b64decode(b64_audio)
    arr = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float64) / 32768.0
    if len(arr) < SR * 2:
        raise RuntimeError("Gemini TTS returned unexpectedly short audio")
    return trim(arr)


def synth_elevenlabs_tts(full_text: str, api_key: str) -> np.ndarray:
    """Synthesize full script in 1 call via ElevenLabs Multilingual v2."""
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()  # Adam (deep documentary)
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = {
        "text": full_text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.80, "style": 0.35, "use_speaker_boost": True},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "xi-api-key": api_key.strip(),
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        mp3_bytes = resp.read()
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
        tf.write(mp3_bytes)
        tmp_mp3 = tf.name
    try:
        raw = subprocess.run(
            ['ffmpeg', '-v', 'error', '-i', tmp_mp3, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
            capture_output=True,
            check=True,
        ).stdout
        return trim(np.frombuffer(raw, dtype=np.float32).astype(np.float64))
    finally:
        if os.path.exists(tmp_mp3):
            os.unlink(tmp_mp3)


def make_edge_speaker(voice: str, speed: float):
    import edge_tts

    # Use natural documentary pacing (+3% instead of fast robotic +8%, warmer -2Hz pitch)
    pct = max(-10, min(6, int(round((float(speed) - 1.0) * 50))))
    rate = f"{pct:+d}%"
    pitch = "-2Hz" if "Ahmet" in voice else "+0Hz"

    async def _synth_to_mp3(text: str, out_mp3: str):
        comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
        await comm.save(out_mp3)

    def say(text: str):
        last_err = None
        for attempt in range(1, 4):
            tmp_mp3 = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
                    tmp_mp3 = tf.name
                asyncio.run(_synth_to_mp3(text, tmp_mp3))
                raw = subprocess.run(
                    ['ffmpeg', '-v', 'error', '-i', tmp_mp3, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                    capture_output=True,
                    check=True,
                ).stdout
                arr = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
                if len(arr) > 0:
                    return trim(arr)
                raise RuntimeError("Empty audio returned by edge-tts")
            except Exception as exc:
                last_err = exc
                print(f"[voice.py] edge-tts attempt {attempt}/3 failed: {exc}", file=sys.stderr, flush=True)
                time.sleep(1.5 * attempt)
            finally:
                if tmp_mp3 and os.path.exists(tmp_mp3):
                    try:
                        os.unlink(tmp_mp3)
                    except OSError:
                        pass
        raise RuntimeError(f"edge-tts failed after 3 attempts: {last_err}")

    return say


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--download', action='store_true')
    ap.add_argument('--voice')
    ap.add_argument('--speed', type=float)
    a = ap.parse_args()
    if a.list:
        print("gemini-2.5-flash-preview-tts (Charon) · elevenlabs · tr-TR-EmelNeural · tr-TR-AhmetNeural")
        return
    if a.download:
        ensure_models()
        return
    if not a.project:
        ap.error('project folder missing')

    P = Path(a.project)
    S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    (P / 'data').mkdir(exist_ok=True)
    lead_s = float(S.get('lead', 0.22))
    outro_s = float(S.get('outro', 0.55))

    full_text = " ".join(ln['text'].strip() for ln in S['lines'])
    eleven_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    # Try premium natural single-pass voices first (ElevenLabs -> Gemini 2.5 Flash TTS)
    single_pass_audio = None
    used_engine = ""
    if eleven_key:
        try:
            print("[voice.py] Synthesizing natural Turkish voice via ElevenLabs...", flush=True)
            single_pass_audio = synth_elevenlabs_tts(full_text, eleven_key)
            used_engine = "elevenlabs:multilingual_v2"
        except Exception as exc:
            print(f"[voice.py] ElevenLabs failed ({exc}), trying next voice engine...", file=sys.stderr, flush=True)

    if single_pass_audio is None and gemini_key:
        try:
            print("[voice.py] Synthesizing natural Turkish documentary voice via Gemini 2.5 Flash TTS...", flush=True)
            single_pass_audio = synth_gemini_tts(full_text, gemini_key)
            used_engine = f"gemini-tts:{os.environ.get('GEMINI_TTS_VOICE', 'Charon')}"
        except Exception as exc:
            print(f"[voice.py] Gemini TTS failed ({exc}), falling back to Edge Neural TTS...", file=sys.stderr, flush=True)

    if single_pass_audio is not None:
        y = np.concatenate([np.zeros(int(lead_s * SR)), single_pass_audio, np.zeros(int(outro_s * SR))])
        y = y / (np.abs(y).max() + 1e-9) * 0.9
        wav_path = P / 'data/narration.wav'
        wavfile.write(wav_path, SR, (y * 32767).astype(np.int16))
        master_wav_inplace(wav_path)
        # Remove stale lines.json so words.py builds exact line timings via Whisper!
        lines_json = P / 'data/lines.json'
        if lines_json.exists():
            lines_json.unlink()
        dur = len(y) / SR
        print(f'data/narration.wav ({dur:.2f} s, {used_engine}) ready. Next: words.py (Whisper builds lines.json)', flush=True)
        return

    # Fallback: Edge Neural TTS (prefer smoother tr-TR-EmelNeural if env requests or default Ahmet with warm mastering)
    voice = os.environ.get("EDGE_TTS_VOICE", "").strip() or a.voice or S.get('voice', 'tr-TR-EmelNeural')
    if voice == 'tr-TR-AhmetNeural' and not os.environ.get("EDGE_TTS_VOICE"):
        # EmelNeural has noticeably more natural Turkish prosody than AhmetNeural in Edge-TTS
        voice = 'tr-TR-EmelNeural'
    speed = float(a.speed or S.get('speed', 1.04))

    use_edge = ('Neural' in voice) or voice.lower().startswith(('tr-', 'es-', 'de-', 'fr-', 'ar-'))
    if use_edge:
        say = make_edge_speaker(voice, speed)
    else:
        ensure_models()
        from kokoro_onnx import Kokoro
        k = Kokoro(str(KDIR / 'kokoro-v1.0.onnx'), str(KDIR / 'voices-v1.0.bin'))
        lang = 'en-gb' if voice.startswith('b') else 'en-us'
        say = lambda text: trim(np.asarray(k.create(text, voice=voice, speed=speed, lang=lang)[0], dtype=np.float64))

    groups, cur = [], []
    for i, ln in enumerate(S['lines']):
        cur.append(i)
        if ln['text'].strip().rstrip('")').endswith(('.', '?', '!')) or ln.get('break') or i == len(S['lines']) - 1:
            groups.append(cur)
            cur = []

    out = [np.zeros(int(lead_s * SR))]
    t = len(out[0]) / SR
    lines = [None] * len(S['lines'])
    for g in groups:
        x = say(' '.join(S['lines'][i]['text'] for i in g))
        cuts = [0.0]
        if len(g) > 1:
            lens = np.array([len(say(S['lines'][i]['text'])) for i in g], dtype=float)
            pauses = silences(x)
            for c in np.cumsum(lens)[:-1] / lens.sum() * len(x) / SR:
                near = [p for p in pauses if abs((p[0] + p[1]) / 2 - c) < 0.4]
                if near:
                    p = min(near, key=lambda p: abs((p[0] + p[1]) / 2 - c))
                    cuts.append((p[0], p[1]))
                else:
                    cuts.append((c, c))
        n = len(x) / SR
        for j, i in enumerate(g):
            a_t = 0.0 if j == 0 else cuts[j][1]
            b_t = n if j == len(g) - 1 else cuts[j + 1][0]
            lines[i] = {'i': i, 'text': S['lines'][i]['text'], 'start': round(t + a_t, 3), 'end': round(t + b_t, 3)}
            print(f'{i:2d} {lines[i]["start"]:6.2f}-{lines[i]["end"]:6.2f}  {S["lines"][i]["text"]}', flush=True)
        gap = np.zeros(int(float(S['lines'][g[-1]].get('gap', S.get('gap', 0.14))) * SR))
        out += [x, gap]
        t += (len(x) + len(gap)) / SR

    out.append(np.zeros(int(outro_s * SR)))
    y = np.concatenate(out)
    y = y / (np.abs(y).max() + 1e-9) * 0.9
    wav_path = P / 'data/narration.wav'
    wavfile.write(wav_path, SR, (y * 32767).astype(np.int16))
    master_wav_inplace(wav_path)
    dur = len(y) / SR
    (P / 'data/lines.json').write_text(
        json.dumps({'duration': round(dur, 3), 'voice': voice, 'speed': speed, 'lines': lines}, indent=1, ensure_ascii=False),
        encoding='utf-8',
    )
    print(f'data/narration.wav ({dur:.2f} s, {voice} studio-mastered) + data/lines.json. Next: words.py', flush=True)


if __name__ == '__main__':
    main()
