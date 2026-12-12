"""Apply the reviewed steady-male mastering profile to bundled offline speech."""

import argparse
from base64 import b64decode, b64encode
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt


APP = Path(__file__).resolve().parents[1]
FFMPEG = APP / "build" / "sovits" / "bin" / "ffmpeg.exe"
BANK_START = "window.YueReadingBank = "
REFERENCE_RMS = 0.096  # Measured from the supplied, authorized male reference.


def decode_mulaw(data):
    codes = np.arange(256) ^ 255
    magnitudes = (((codes & 15) << 3) + 132) << ((codes >> 4) & 7)
    table = np.where(codes & 128, 132 - magnitudes, magnitudes - 132) / 32768
    return table[np.frombuffer(data, dtype=np.uint8)]


def encode_mulaw(signal):
    samples = np.round(np.clip(signal, -1, 1) * 32767).astype(np.int32)
    signs = (samples < 0).astype(np.int32) << 7
    magnitude = np.minimum(np.abs(samples), 32635) + 132
    exponent = np.searchsorted([256, 512, 1024, 2048, 4096, 8192, 16384], magnitude, side="right")
    mantissa = (magnitude >> (exponent + 3)) & 15
    return (255 ^ (signs | (exponent << 4) | mantissa)).astype(np.uint8).tobytes()


def shape(signal, rate):
    # Keep each Jyutping syllable's original tone and duration.  Only remove
    # low rumble, open the consonant band and set the active level to the
    # supplied reference's measured level.
    highpass = butter(2, 60, btype="highpass", fs=rate, output="sos")
    presence = butter(2, (1800, 4100), btype="bandpass", fs=rate, output="sos")
    output = sosfilt(highpass, signal)
    output += .16 * sosfilt(presence, output)
    active = output[np.abs(output) > .012]
    if len(active):
        gain = min(REFERENCE_RMS / np.sqrt(np.mean(active ** 2)), .78 / max(np.max(np.abs(output)), .001), 1.45)
        output *= gain
    fade = max(1, round(rate * .004))
    output[:fade] *= np.linspace(0, 1, fade)
    output[-fade:] *= np.linspace(1, 0, fade)
    return output


def remaster_bank():
    path = APP / "assets" / "reading-bank.js"
    bank = json.loads(path.read_text(encoding="utf-8").strip().removeprefix(BANK_START).removesuffix(";"))
    male = bank["voices"]["male"]
    old = b64decode(male["samples"])
    encoded, offsets = bytearray(), [0]
    for start, end in zip(male["offsets"], male["offsets"][1:]):
        if end > start:
            encoded.extend(encode_mulaw(shape(decode_mulaw(old[start:end]), bank["rate"])))
        offsets.append(len(encoded))
    male.update(offsets=offsets, samples=b64encode(encoded).decode("ascii"), preset="steady-male-v2")
    temporary = path.with_suffix(".tmp")
    temporary.write_text(BANK_START + json.dumps(bank, separators=(",", ":")) + ";\n", encoding="utf-8")
    temporary.replace(path)
    return len(bank["keys"])


def male_clip(path):
    name = path.name
    return bool(re.fullmatch(r"\d-\d-\d(?:-male-(?:slow|fast))?\.mp3", name)
                or re.fullmatch(r"song-[12]-read-\d(?:-male-(?:slow|fast))?\.mp3", name))


def remaster_clip(path, staging):
    target = staging / path.name
    # The reference is already near -22 LUFS.  The limiter prevents the
    # clarity lift from making phone playback harsh or clipped.
    filters = "highpass=f=60,equalizer=f=2500:t=o:w=1.2:g=1.1,equalizer=f=6200:t=o:w=1.1:g=-1.0,alimiter=limit=0.80"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", path, "-af", filters,
                    "-ac", "1", "-ar", "32000", "-c:a", "libmp3lame", "-b:a", "48k", target], check=True)


def remaster_clips():
    source = APP / "assets" / "audio"
    staging = APP / "build" / "steady-male-audio"
    staging.mkdir(parents=True, exist_ok=True)
    clips = [path for path in source.glob("*.mp3") if male_clip(path)]
    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(lambda path: remaster_clip(path, staging), clips))
    for clip in clips:
        (staging / clip.name).replace(clip)
    return len(clips)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank-only", action="store_true")
    args = parser.parse_args()
    bank = remaster_bank()
    clips = 0 if args.bank_only else remaster_clips()
    print(f"Remastered {bank} male Jyutping syllables and {clips} male course clips.")


if __name__ == "__main__":
    main()
