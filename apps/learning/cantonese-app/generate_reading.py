"""Build the offline Cantonese syllable bank used for free-text reading."""

import argparse
from base64 import b64encode
import json
from pathlib import Path
import re
import subprocess

import numpy as np

from generate_audio import APP, VOICES, open_synth


SAMPLE_RATE = 12000


def syllable_list():
    return json.loads(subprocess.check_output([
        "node", "-e", r"""
        const fs = require("node:fs"), vm = require("node:vm");
        const box = vm.createContext({});
        vm.runInContext(fs.readFileSync("assets/vendor/to-jyutping.js", "utf8"), box);
        const keys = new Set();
        for (let point = 0; point <= 0x10ffff; point++) {
          const char = String.fromCodePoint(point);
          if (!/\p{Script=Han}/u.test(char)) continue;
          const candidates = box.ToJyutping.getJyutpingCandidates(char)[0]?.[1] || [];
          for (const candidate of candidates) {
            for (const token of candidate.split(" ")) {
              if (/^[a-z]+[1-6]$/.test(token)) keys.add(token);
            }
          }
        }
        console.log(JSON.stringify([...keys].sort()));
        """
    ], cwd=APP, encoding="utf-8"))


def pronunciation(token):
    match = re.fullmatch(r"(h?)(m|ng)([1-6])", token)
    if not match:
        return token
    onset, nasal, tone = match.groups()
    nasal = "m-" if nasal == "m" else "ng"
    return f"[[{onset}'{nasal}{tone}]]"


def encode_mulaw(signal):
    samples = np.round(signal * 32767).astype(np.int32)
    signs = (samples < 0).astype(np.int32) << 7
    magnitude = np.minimum(np.abs(samples), 32635) + 132
    exponent = np.searchsorted([256, 512, 1024, 2048, 4096, 8192, 16384], magnitude, side="right")
    mantissa = (magnitude >> (exponent + 3)) & 15
    return (255 ^ (signs | (exponent << 4) | mantissa)).astype(np.uint8).tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("espeak_dir", type=Path)
    args = parser.parse_args()
    engine, rate, synthesize, phonemes = open_synth(args.espeak_dir)
    engine.espeak_SetParameter(1, 160, 0)
    tokens = syllable_list()
    data = {}
    ratio = SAMPLE_RATE / rate
    grid = np.arange(-24, 25)
    lowpass = np.sinc(0.9 * ratio * grid) * np.hamming(len(grid))
    lowpass /= lowpass.sum()
    omitted = set()
    for voice, variant in VOICES.items():
        if engine.espeak_SetVoiceByName(variant):
            raise RuntimeError(f"Could not load {voice} Jyutping voice")
        offsets = [0]
        samples = bytearray()
        for token in tokens:
            text = pronunciation(token)
            phones = phonemes(text)
            if re.findall(r"[1-6]", phones) != [token[-1]] or "(" in phones:
                omitted.add(token)
                offsets.append(len(samples))
                continue
            signal = np.frombuffer(synthesize(text), dtype="<i2").astype(float) / 32768
            active = np.flatnonzero(np.abs(signal) > 0.007)
            pad = round(rate * .008)
            signal = signal[max(0, active[0] - pad):active[-1] + pad + 1]
            signal = np.convolve(signal, lowpass, mode="same")
            signal = np.interp(np.arange(0, len(signal), 1 / ratio), np.arange(len(signal)), signal)
            signal *= min(2, .75 / np.max(np.abs(signal)))
            fade = round(SAMPLE_RATE * .003)
            signal[:fade] *= np.linspace(0, 1, fade)
            signal[-fade:] *= np.linspace(1, 0, fade)
            samples.extend(encode_mulaw(signal))
            offsets.append(len(samples))
        data[voice] = {"offsets": offsets, "samples": b64encode(samples).decode("ascii")}
    engine.espeak_Terminate()
    if len(tokens) - len(omitted) < 2400:
        raise ValueError(f"Only {len(tokens) - len(omitted)} pronunciations were synthesized")
    payload = {"rate": SAMPLE_RATE, "keys": tokens, "voices": data}
    output = APP / "assets" / "reading-bank.js"
    temp = APP / "build" / "reading-bank.js"
    temp.parent.mkdir(exist_ok=True)
    temp.write_text("window.YueReadingBank = " + json.dumps(payload, separators=(",", ":")) + ";\n", encoding="utf-8")
    temp.replace(output)
    print(f"Generated {len(tokens) - len(omitted)} syllables per voice, {output.stat().st_size:,} bytes.")
    if omitted:
        print("Unavailable syllables:", " ".join(sorted(omitted)))


if __name__ == "__main__":
    main()
