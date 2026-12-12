"""Generate the bundled speech and original song MP3s from course Jyutping."""

import argparse
from array import array
import ctypes
import json
from pathlib import Path
import re
import subprocess
import numpy as np


APP = Path(__file__).resolve().parent
PUNCTUATION = {"，": ",", "？": "?", "！": "!", "。": "."}
PHONEME_UTF8 = 0x101
VOICES = {"male": b"yue-Latn-jyutping", "female": b"yue-Latn-jyutping+f3"}
SPEEDS = {"slow": 0.75, "normal": 1, "fast": 1.25}


def synthesis_text(card):
    syllables = card["ping"].split()
    if len(syllables) != sum(char not in PUNCTUATION for char in card["text"]):
        raise ValueError(f"Character and Jyutping counts differ for {card['id']}")
    # eSpeak's Jyutping text rules drop the tone of standalone m.
    tokens = iter("[['m-4]]" if token == "m4" else token for token in syllables)
    return " ".join(
        PUNCTUATION[char] if char in PUNCTUATION else next(tokens)
        for char in card["text"]
    )


def measured_pitch(signal, rate):
    """Estimate the median voiced pitch for aligning a sung syllable to a note."""
    width = round(0.045 * rate)
    low, high = round(rate / 400), round(rate / 70)
    estimates = []
    for start in range(0, len(signal) - width, round(0.012 * rate)):
        frame = signal[start:start + width].astype(float)
        frame -= frame.mean()
        if np.sqrt(np.mean(frame ** 2)) < 0.015:
            continue
        corr = np.correlate(frame, frame, mode="full")[width - 1:]
        peaks = [
            lag for lag in range(low, high)
            if corr[lag - 1] < corr[lag] >= corr[lag + 1] and corr[lag] > 0.55 * corr[0]
        ]
        if peaks:
            strongest = max(corr[lag] for lag in peaks)
            estimates.append(rate / next(lag for lag in peaks if corr[lag] >= 0.88 * strongest))
    return float(np.median(estimates)) if estimates else None


def tempo_filter(factor):
    stages = []
    while factor < 0.5:
        stages.append("atempo=0.5")
        factor *= 2
    while factor > 2:
        stages.append("atempo=2")
        factor /= 2
    return ",".join([*stages, f"atempo={factor:.6f}"])


def frequency(note):
    return 440 * 2 ** ((note - 69) / 12)


def pcm16(signal):
    return np.round(np.clip(signal, -1, 1) * 32767).astype("<i2").tobytes()


def make_song(song, rate, ffmpeg, synthesize, save_mix):
    beat = 60 / song["bpm"]
    transpose = -2 if song["id"] == "song-2" else 0
    tone_notes = {1: 57, 2: 55, 3: 55, 4: 50, 5: 52, 6: 52}
    roots = [55, 50, 52, 55]
    phrases = []

    def pluck(note, length, level):
        t = np.arange(length) / rate
        angle = 2 * np.pi * frequency(note + transpose) * t
        envelope = (1 - np.exp(-160 * t)) * np.exp(-4 * t)
        return level * (np.sin(angle) + 0.26 * np.sin(2 * angle)) * envelope

    for line_index, line in enumerate(song["lines"]):
        tokens = line["ping"].split()
        phrase = np.zeros(round(beat * (len(tokens) + 1.25) * rate))
        for index, token in enumerate(tokens):
            text = "[['m-4]]" if token == "m4" else token
            signal = np.frombuffer(synthesize(text), dtype="<i2").astype(float) / 32768
            heard = np.flatnonzero(np.abs(signal) > 0.008)
            signal = signal[max(0, heard[0] - rate // 100):heard[-1] + rate // 100]
            note = tone_notes[int(token[-1])]
            target = frequency(note + transpose)
            pitch = measured_pitch(signal, rate)
            if pitch:
                ratio = np.clip(target / pitch, 0.68, 1.65)
                signal = np.interp(np.arange(0, len(signal), ratio), np.arange(len(signal)), signal)
            syllable_length = round(rate * beat * (1.38 if index == len(tokens) - 1 else 0.86))
            adjusted = subprocess.check_output(
                [*ffmpeg, "-af", tempo_filter(len(signal) / syllable_length), "-f", "s16le", "pipe:1"],
                input=pcm16(signal),
            )
            voice = np.frombuffer(adjusted, dtype="<i2")[:syllable_length].astype(float) / 32768
            if len(voice) < rate * 0.06 or np.max(np.abs(voice)) < 0.025:
                raise RuntimeError(f"Missing sung syllable {token} in {line['sungId']}")
            fade = min(round(rate * 0.016), len(voice) // 2)
            if fade:
                voice[:fade] *= np.linspace(0, 1, fade)
                voice[-fade:] *= np.linspace(1, 0, fade)
            offset = round(rate * beat * (index + 0.22))
            phrase[offset:offset + len(voice)] += voice * 0.86
            phrase[offset:offset + syllable_length] += pluck(note + 12, syllable_length, 0.052)
        bass = roots[line_index]
        for pulse in range(len(tokens) + 1):
            offset = round(rate * beat * pulse)
            length = min(round(rate * beat * 1.1), len(phrase) - offset)
            harmony = bass - 12 if pulse % 2 == 0 else bass + (3 if line_index == 2 else 4)
            phrase[offset:offset + length] += pluck(harmony, length, 0.075)
        phrases.append(phrase)
        save_mix(line["sungId"], phrase)
    intro_length = round(beat * 2 * rate)
    intro = pluck(55, intro_length, 0.13) + pluck(62, intro_length, 0.08)
    save_mix(song["id"] + "-full", np.concatenate([intro, *phrases]))


def open_synth(espeak_dir):
    root = espeak_dir.resolve()
    synth = ctypes.CDLL(str(root / "espeak-ng.dll"))
    # AUDIO_OUTPUT_SYNCHRONOUS sends PCM to the callback without using speakers.
    rate = synth.espeak_Initialize(2, 0, str(root).encode("utf-8"), 0x8000)
    if rate <= 0:
        raise RuntimeError("Could not initialize the eSpeak NG Jyutping voice")
    synth.espeak_SetParameter(1, 140, 0)  # Rate, words per minute
    synth.espeak_SetParameter(2, 80, 0)   # Volume
    synth.espeak_TextToPhonemes.restype = ctypes.c_char_p
    synth.espeak_Synth.argtypes = (
        ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_int,
        ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p,
    )
    pcm = bytearray()

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p)
    def receive(samples, count, events):
        if samples and count:
            pcm.extend(ctypes.string_at(samples, count * 2))
        return 0

    synth.espeak_SetSynthCallback(receive)

    def phonemes(text):
        remaining = ctypes.c_char_p(text.encode("ascii"))
        clauses = []
        while remaining.value:
            clause = synth.espeak_TextToPhonemes(ctypes.byref(remaining), PHONEME_UTF8, 0)
            if clause:
                clauses.append(clause.decode("ascii"))
        return " ".join(clauses)

    def synthesize(text):
        text = text.encode("ascii")
        pcm.clear()
        status = synth.espeak_Synth(text, len(text) + 1, 0, 1, 0, PHONEME_UTF8, None, None)
        samples = array("h")
        samples.frombytes(pcm)
        if status or len(samples) < rate / 10 or max(map(abs, samples)) < 1000:
            raise RuntimeError(f"No usable audio for {text!r}")
        return bytes(pcm)

    # The caller keeps the callback alive as long as the engine is active.
    synth.sample_callback = receive
    return synth, rate, synthesize, phonemes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("espeak_dir", type=Path, help="Directory with espeak-ng.dll and espeak-ng-data")
    parser.add_argument("ffmpeg", type=Path, help="Path to FFmpeg with the libmp3lame encoder")
    args = parser.parse_args()
    data = json.loads(subprocess.check_output([
        "node", "-e", r"""
        const fs = require("node:fs");
        eval(fs.readFileSync("assets/courses.js", "utf8")
          + "\nconsole.log(JSON.stringify({cards: [...cardsById.values()], songs}));");
        """
    ], cwd=APP, encoding="utf-8"))
    synth, rate, synthesize, phonemes = open_synth(args.espeak_dir)
    output = APP / "assets" / "audio"
    output.mkdir(exist_ok=True)
    ffmpeg = [
        str(args.ffmpeg.resolve()), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", "pipe:0",
    ]

    def mp3_args(clip_id):
        return ["-c:a", "libmp3lame", "-b:a", "48k", str(output / (clip_id + ".mp3"))]

    def save_mix(clip_id, signal):
        subprocess.run([*ffmpeg, *mp3_args(clip_id)], input=pcm16(signal), check=True)

    cards = data["cards"] + [line for song in data["songs"] for line in song["lines"]]
    for voice, variant in VOICES.items():
        if synth.espeak_SetVoiceByName(variant) != 0:
            raise RuntimeError(f"Could not load {voice} Jyutping voice")
        for card in cards:
            text = synthesis_text(card)
            phones = phonemes(text)
            if re.findall(r"[1-6]", phones) != re.findall(r"[1-6]", card["ping"]):
                raise ValueError(f"Tone mismatch for {card['id']}: {phones}")
            sample = synthesize(text)
            args = [
                *ffmpeg, "-filter_complex",
                "[0:a]asplit=3[a][normal][b];[a]atempo=0.75[slow];[b]atempo=1.25[fast]",
            ]
            for speed in SPEEDS:
                clip_id = card["id"] if voice == "male" and speed == "normal" else f"{card['id']}-{voice}-{speed}"
                args.extend(["-map", f"[{speed}]", *mp3_args(clip_id)])
            subprocess.run(args, input=sample, check=True)

    synth.espeak_SetParameter(1, 100, 0)
    for song in data["songs"]:
        make_song(song, rate, ffmpeg, synthesize, save_mix)

    synth.espeak_Terminate()
    print(f"Generated {len(cards)} spoken lines in both voices at three speeds, plus {len(data['songs'])} songs.")


if __name__ == "__main__":
    main()
