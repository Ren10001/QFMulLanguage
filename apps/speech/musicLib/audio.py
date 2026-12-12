"""Audio measurements used by reference admission and speech QC."""

import numpy as np
import soundfile as sf


def db(value):
    return float(20 * np.log10(max(float(value), 1e-10)))


def load(path):
    signal, rate = sf.read(path, dtype="float32", always_2d=True)
    samples = signal.mean(axis=1)
    if not len(samples) or not np.isfinite(samples).all() or not np.any(samples):
        raise ValueError(f"音频为空、无声或包含无效样本：{path}")
    return samples, rate


def rms_db(signal):
    return db(np.sqrt(np.mean(np.square(signal, dtype="float64"))))


def measurements(signal, rate, pitch=True):
    peak = float(np.max(np.abs(signal)))
    frame = max(1, rate // 50)
    n = len(signal) // frame
    powers = np.mean(signal[:n * frame].reshape(n, frame) ** 2, axis=1) if n else np.array([peak ** 2])
    threshold = max(float(np.percentile(powers, 95)), 1e-10) * 10 ** (-25 / 10)
    spectral = np.abs(np.fft.rfft(signal * np.hanning(len(signal)))) ** 2
    band = np.fft.rfftfreq(len(signal), 1 / rate) > 8000
    data = {
        "sr": rate, "dur_s": round(len(signal) / rate, 4),
        "peak_dbfs": round(db(peak), 2), "rms_dbfs": round(rms_db(signal), 2),
        "pause_ratio": round(float(np.mean(powers <= threshold)), 4),
        "hf_ratio_8k": round(float(spectral[band].sum() / max(spectral.sum(), 1e-20)), 5),
        "clip_samples": int(np.count_nonzero(np.abs(signal) >= 0.999)),
    }
    if pitch:
        try:
            import pyworld
        except ImportError:
            import librosa
            f0, _, _ = librosa.pyin(signal, fmin=65, fmax=500, sr=rate,
                                    frame_length=max(1024, int(rate * .045)))
        else:
            x = np.ascontiguousarray(signal, dtype=np.float64)
            f0, times = pyworld.dio(x, rate, f0_floor=65, f0_ceil=500)
            f0 = pyworld.stonemask(x, f0, times, rate)
        voiced = f0[np.isfinite(f0) & (f0 > 0)]
        data["f0_med_hz"] = round(float(np.median(voiced)), 2) if len(voiced) >= 5 else None
        data["f0_std_hz"] = round(float(np.std(voiced)), 2) if len(voiced) >= 5 else None
    return data
