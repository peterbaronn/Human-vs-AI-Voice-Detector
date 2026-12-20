"""Periksa audio mono mentah sebelum normalisasi, penambahan derau atau XLS-R."""
import numpy as np

class NoSpeech(ValueError):
    pass

def check_speech(y, sr):
    if sr != 16000 or y.ndim != 1 or not np.isfinite(y).all():
        raise ValueError("Format audio tidak valid.")
    if len(y) < sr // 2:
        raise NoSpeech("**Rekaman terlalu pendek**\n\nCoba rekam satu kalimat selama 3 detik atau lebih.")
    if np.max(np.abs(y)) > 1e-5:
        from silero_vad_lite import SileroVAD
        vad = SileroVAD(sr)  # state terpisah untuk setiap rekaman
        active = streak = longest = 0
        for i in range(0, len(y) - 511, 512):
            frame = np.clip(y[i:i+512], -1, 1).astype('<f4', copy=False)
            if vad.process(frame.tobytes()) >= 0.5:
                active += 1
                streak += 1
                longest = max(longest, streak)
                if active >= 10 and longest >= 5:
                    return
            else:
                streak = 0
    raise NoSpeech("**Tidak ada ucapan terdeteksi**\n\nSuara belum cukup jelas. Dekatkan mikrofon dan ucapkan satu kalimat selama sekitar 3 detik.")
