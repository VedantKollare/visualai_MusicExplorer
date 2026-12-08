"""Apply the same audio preparation to corpus tracks and uploaded queries."""
from math import gcd

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


def load_audio(path, target_rate=None, start_s=0, duration_s=30):
    """Read a bounded excerpt, mix to mono and optionally resample."""
    try:
        with sf.SoundFile(path) as source:
            rate = source.samplerate
            source.seek(min(int(start_s * rate), len(source)))
            audio = source.read(int(duration_s * rate), dtype="float32", always_2d=True)
        audio = audio.mean(axis=1)
    except (RuntimeError, OSError, ValueError) as exc:
        raise ValueError(f"Cannot decode audio: {exc}") from exc
    if len(audio) < rate // 10 or not np.isfinite(audio).all():
        raise ValueError("Audio is empty, shorter than 0.1 seconds or contains invalid samples.")
    if np.max(np.abs(audio)) < 1e-7:
        raise ValueError("Audio excerpt is silent.")
    if target_rate and rate != target_rate:
        factor = gcd(rate, target_rate)
        audio = resample_poly(audio, target_rate // factor, rate // factor).astype("float32")
        rate = target_rate
    return audio, rate


def audio_windows(audio, rate, seconds=10):
    """Include each part of the excerpt once, including a short final window."""
    size = int(rate * seconds)
    return [audio[start:start + size] for start in range(0, len(audio), size)]

