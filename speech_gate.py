"""Saring audio mentah sebelum normalisasi, penambahan derau, dan klasifikasi."""
from collections import deque
import numpy as np


class NoSpeech(ValueError):
    """Audio tidak memberikan bukti ucapan yang cukup untuk klasifikasi."""


FRAME = 512  # 32 ms pada 16 kHz
WINDOW = 50  # 1,6 detik
MIN_ACTIVE = 25
MIN_STREAK = 7
MIN_CONFIDENCE = 0.80


def _plausible_frame(frame):
    # Tolak energi yang terkonsentrasi pada satu impuls singkat.
    energy = np.mean(frame.reshape(8, 64) ** 2, axis=1)
    if energy.mean() < 1e-8 or np.count_nonzero(energy > energy.max() * 0.04) < 4:
        return False
    # Nada tunggal (misalnya bunyi bip) sering hanya mengisi beberapa bin FFT.
    power = np.abs(np.fft.rfft(frame * np.hanning(FRAME))) ** 2
    return np.partition(power, -4)[-4:].sum() < 0.94 * power.sum()


def _has_speech(y, vad):
    # Masing-masing jendela berdiri sendiri, tanpa akumulasi antarjeda panjang.
    recent = deque(maxlen=WINDOW)
    for i in range(0, len(y) - FRAME + 1, FRAME):
        frame = np.clip(y[i:i+FRAME], -1, 1).astype('<f4', copy=False)
        confidence = vad.process(frame.tobytes())
        recent.append(confidence >= MIN_CONFIDENCE and _plausible_frame(frame))
        if sum(recent) >= MIN_ACTIVE:
            streak = 0
            for active in recent:
                streak = streak + 1 if active else 0
                if streak >= MIN_STREAK:
                    return True
    return False


def check_speech(y, sr):
    if sr != 16000 or y.ndim != 1 or not np.isfinite(y).all():
        raise ValueError("Format audio tidak valid.")
    if len(y) < 3 * sr:
        raise NoSpeech("**Audio terlalu pendek**\n\nRekam ulang atau unggah audio berdurasi minimal 3 detik.")
    peak = float(np.max(np.abs(y)))
    if len(y) >= FRAME * MIN_ACTIVE and peak > 1e-4:
        from silero_vad_lite import SileroVAD
        # Kompensasi terbatas hanya untuk VAD. Sinyal ke XLS-R tetap asli.
        probe = y * min(3.0, 0.02 / peak) if peak < 0.02 else y
        if _has_speech(probe, SileroVAD(sr)):
            return
    raise NoSpeech("**Tidak ada ucapan terdeteksi**\n\nBelum ada ucapan yang cukup jelas untuk dianalisis. Coba ucapkan satu kalimat selama 3–10 detik di dekat mikrofon.")
