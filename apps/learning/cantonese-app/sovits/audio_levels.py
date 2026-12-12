"""Raise quiet recordings using active signal level and peak headroom."""

from array import array
from math import sqrt


def adjust_pcm_level(pcm, rate, reduce_loud=False):
    samples = array("h", pcm)
    if not samples:
        return pcm
    peak = max(map(abs, samples))
    if peak >= 0.85 * 32767 and not reduce_loud:
        return pcm
    width = max(1, rate // 100)
    blocks = (samples[start:start + width] for start in range(0, len(samples), width))
    powers = [sum(sample * sample for sample in block) / len(block) for block in blocks]
    threshold = max(65**2, max(powers) * .0025)
    active = [power for power in powers if power > threshold]
    if not active:
        return pcm
    rms = sqrt(sum(active) / len(active))
    gain = min(10**(9 / 20), 32767 * 10**(-18 / 20) / rms, .85 * 32767 / peak)
    if gain <= 1 and not reduce_loud:
        return pcm
    return array("h", (round(sample * gain) for sample in samples)).tobytes()
