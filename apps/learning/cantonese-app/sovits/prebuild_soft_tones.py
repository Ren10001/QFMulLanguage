"""Prepare teaching syllables using the soft female preset and fixed tone contours."""

import argparse
from base64 import b64decode, b64encode
import io
from itertools import chain
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np
import pyworld
from scipy.signal import resample_poly, sosfilt

from offline import allow_loopback_only
from prebuild_soft_female import (APP, FFMPEG, OUTPUT, PCM_RATE, SOURCE, make_mp3,
                                  split_audio, synthesis_settings, synthesize)
from pronunciation import configure_cantonese


WORK = OUTPUT / "teaching-tones"
FU = ("夫", "虎", "副", "扶", "婦", "父")
# Relative pitch in semitones for the lesson's high, rising, middle,
# falling, low-rising and low-level contours.
PITCH = ((2.7, 2.7, 2.7), (-1.2, -.3, 2.5), (0, 0, 0),
         (-1.4, -2.9, -3.6), (-3.0, -2.2, -.2), (-2.0, -2.0, -2.0))
BANK_START = "window.YueReadingBank = "
COMPOUND_SYLLABLES = {
    "deu6": ("de6", "zaau1", "glide"),
    "lem2": ("le2", "zam1", "nasal"),
    "jen1": ("je1", "sin1", "nasal"),
    "gep6": ("ge6", "zaap6", "stop"),
    "pet6": ("pe6", "baat3", "stop"),
    "oet1": ("goe3", "baat3", "stop"),
}
COMPONENT_CHARACTERS = {"de6": "地", "le2": "李", "je1": "衣", "ge6": "記", "pe6": "皮"}


def jyutping_audio():
    script = r'''
      const fs = require("node:fs");
      eval(["courses.js", "jyutping.js"].map(file => fs.readFileSync("assets/" + file, "utf8")).join("\n")
        + "\nconsole.log(JSON.stringify(jyutpingLessons.flatMap(lesson => ["
        + "...lesson.sections.flatMap(([, rows]) => rows.map(([, text, ping]) => [text, ping])),"
        + "...lesson.cards.map(({text, ping}) => [text, ping])])));");
    '''
    rows = json.loads(subprocess.check_output(["node", "-e", script], cwd=APP, encoding="utf-8"))
    expected = {f"fu{tone}": character for tone, character in enumerate(FU, 1)}
    for text, ping in rows:
        characters = re.findall(r"[\u3400-\u9fff]", text.split("（")[0])
        tokens = ping.split()
        for index, token in enumerate(tokens):
            expected.setdefault(token, characters[index] if index < len(characters) else "")
    return expected


def lesson_audio():
    script = r'''
      const fs = require("node:fs");
      eval(fs.readFileSync("assets/courses.js", "utf8")
        + "\nconsole.log(JSON.stringify({guides: Object.values(toneGuide).flat(), songs}));");
    '''
    data = json.loads(subprocess.check_output(["node", "-e", script], cwd=APP, encoding="utf-8"))
    expected = {f"fu{tone}": character for tone, character in enumerate(FU, 1)}
    expected["sik1"] = "識"
    examples = [(text, ping) for text, ping, _ in data["guides"]]
    examples.extend((line["text"], line["ping"]) for song in data["songs"] for line in song["lines"])
    for text, ping in examples:
        characters = re.findall(r"[\u3400-\u9fff]", text)
        for token, character in zip(ping.split(), characters, strict=True):
            expected.setdefault(token, character)
    return expected, data["songs"]


def prepare_tokens(expected, port):
    os.chdir(SOURCE)
    sys.path[:0] = [str(SOURCE), str(SOURCE / "GPT_SoVITS")]
    configure_cantonese()
    from text.cantonese import get_jyutping, text_normalize
    from ToJyutping import get_jyutping_list

    pending = []
    for token, character in expected.items():
        if (WORK / f"{token}.wav").is_file():
            continue
        tone = re.fullmatch(r"fu([1-6])", token)
        if tone:
            raw = OUTPUT / f"1-2-{tone[1]}.wav"
            if raw.is_file():
                (WORK / f"{token}.wav").write_bytes(raw.read_bytes())
                continue
        reading = get_jyutping(text_normalize(character))
        if reading != [token]:
            # The same syllable can be generated using a character whose
            # isolated reading matches the teaching text's context.
            for point in chain(range(0x4e00, 0xa000), range(0x3400, 0x4dc0), range(0x20000, 0x323b0)):
                alternate = chr(point)
                if get_jyutping_list(alternate) != [(alternate, token)]:
                    continue
                try:
                    if get_jyutping(text_normalize(alternate)) == [token]:
                        character = alternate
                        break
                except (TypeError, ValueError):
                    continue
            else:
                print(f"Using the calibrated offline syllable for {token} ({character}).", flush=True)
                continue
        pending.append({"id": token, "text": character})

    def generate(batch):
        for seed in ((17251,) if len(batch) > 1 else (17251, 24680, 17243)):
            try:
                clips = synthesize(batch, port, minimum=.11, seed=seed)
                break
            except (ValueError, wave.Error, EOFError):
                continue
        else:
            if len(batch) == 1:
                print(f"Using the shaped offline syllable for {batch[0]['id']}.", flush=True)
                return
            middle = len(batch) // 2
            generate(batch[:middle])
            generate(batch[middle:])
            return
        for token, pcm in clips.items():
            temp = WORK / f"{token}.tmp"
            with wave.open(str(temp), "wb") as output:
                output.setparams((1, 2, PCM_RATE, 0, "NONE", "not compressed"))
                output.writeframes(pcm)
            temp.replace(WORK / f"{token}.wav")
        print("Generated " + ", ".join(clips), flush=True)

    for start in range(0, len(pending), 12):
        generate(pending[start:start + 12])


def prepare_jyutping(expected):
    os.chdir(SOURCE)
    sys.path[:0] = [str(SOURCE), str(SOURCE / "GPT_SoVITS")]
    configure_cantonese()
    from text import cantonese, symbols2

    needed = {**expected, **COMPONENT_CHARACTERS}
    pending = []
    for token, character in needed.items():
        if (WORK / f"{token}.wav").is_file() or token in COMPOUND_SYLLABLES:
            continue
        phones, _ = cantonese.jyuping_to_initials_finals_tones([token])
        if not phones or any(phone not in symbols2.symbols for phone in phones):
            raise ValueError(f"Unsupported model pronunciation: {token} ({phones})")
        pending.append({"id": token, "text": cantonese.text_normalize(character)})
    if not pending:
        return

    from GPT_SoVITS.TTS_infer_pack.TTS import TTS, TTS_Config
    import soundfile
    import torch

    torch.set_num_threads(6)
    model = TTS(TTS_Config(str(APP / "sovits" / "tts_cpu.yaml")))
    default_reading = cantonese.get_jyutping

    def generate(cards):
        readings = {card["text"]: card["id"] for card in cards}

        def checked_reading(text):
            character = text.strip(".,?!")
            if character not in readings:
                return default_reading(text)
            return [readings[character] if item == character else item for item in text]

        cantonese.get_jyutping = checked_reading
        try:
            for seed in (17251, 24680, 17243):
                rate, pcm = next(model.run(synthesis_settings(cards, seed)))
                buffer = io.BytesIO()
                soundfile.write(buffer, pcm, rate, format="WAV")
                try:
                    clips = split_audio(buffer.getvalue(), cards, minimum=.11)
                    break
                except ValueError:
                    continue
            else:
                if len(cards) == 1:
                    raise ValueError(f"No usable female sample for {cards[0]['id']}")
                middle = len(cards) // 2
                generate(cards[:middle])
                generate(cards[middle:])
                return
        finally:
            cantonese.get_jyutping = default_reading
        for token, pcm in clips.items():
            temp = WORK / f"{token}.tmp"
            with wave.open(str(temp), "wb") as output:
                output.setparams((1, 2, PCM_RATE, 0, "NONE", "not compressed"))
                output.writeframes(pcm)
            temp.replace(WORK / f"{token}.wav")
        print("Generated " + ", ".join(clips), flush=True)

    batch = []
    for card in pending:
        if len(batch) == 8 or any(item["text"] == card["text"] for item in batch):
            generate(batch)
            batch = []
        batch.append(card)
    if batch:
        generate(batch)


def equalize(samples, rate, offline=False):
    filters = ((330, 2, .9), (750, -5, .9), (2800, 1.25, 1.2)) if offline else ((2800, 1.25, 1.2),)
    sections = []
    for frequency, gain, quality in filters:
        angle = 2 * np.pi * frequency / rate
        amplitude = 10 ** (gain / 40)
        alpha = np.sin(angle) / (2 * quality)
        a0 = 1 + alpha / amplitude
        b1 = -2 * np.cos(angle) / a0
        sections.append([(1 + alpha * amplitude) / a0, b1, (1 - alpha * amplitude) / a0,
                         1, b1, (1 - alpha / amplitude) / a0])
    return sosfilt(sections, samples)


def samples_from_wave(path):
    with wave.open(str(path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, PCM_RATE):
            raise ValueError(f"Unexpected format for {path.name}")
        return np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2").astype(float) / 32768


def pitch_track(samples):
    estimates, times = pyworld.dio(samples, PCM_RATE, f0_floor=100, f0_ceil=440)
    refined = pyworld.stonemask(samples, estimates, times, PCM_RATE)
    if np.count_nonzero(refined) < 6:
        refined, times = pyworld.harvest(samples, PCM_RATE, f0_floor=100, f0_ceil=440)
    if np.count_nonzero(refined) < 6:
        raise ValueError("Too few voiced frames for tone calibration")
    return refined, times


def calibrate(token, samples, middle_pitch):
    f0, times = pitch_track(samples)
    voiced = np.flatnonzero(f0 > 0)
    spectral = pyworld.cheaptrick(samples, f0, times, PCM_RATE)
    aperiodic = pyworld.d4c(samples, f0, times, PCM_RATE)
    target = f0.copy()
    curve = np.interp(np.linspace(0, 1, len(voiced)), (0, .5, 1), PITCH[int(token[-1]) - 1])
    target[voiced] = middle_pitch * 2 ** (curve / 12)
    voiced_output = pyworld.synthesize(target, spectral, aperiodic, PCM_RATE)[:len(samples)]
    voiced_output = np.pad(voiced_output, (0, len(samples) - len(voiced_output)))

    # Keep the original consonants, including the unvoiced closure at -p/-t/-k.
    positions = np.arange(len(samples)) / PCM_RATE
    mask = np.interp(positions, times, (f0 > 0).astype(float), left=0, right=0)
    width = PCM_RATE * 8 // 1000
    mask = np.convolve(mask, np.full(width, 1 / width), mode="same")
    output = equalize(samples * (1 - mask) + voiced_output * mask, PCM_RATE)
    active = output[np.abs(output) >= .008]
    if not len(active):
        raise ValueError("Calibrated audio is silent")
    gain = min(1.5, .60 / np.max(np.abs(output)), .078 / np.sqrt(np.mean(active ** 2)))
    output *= gain
    fade = np.linspace(0, 1, PCM_RATE * 4 // 1000)
    output[:len(fade)] *= fade
    output[-len(fade):] *= fade[::-1]
    return output


def assemble_syllable(token, middle_pitch):
    body_key, tail_key, coda = COMPOUND_SYLLABLES[token]

    def voiced_clip(key):
        samples = samples_from_wave(WORK / f"{key}.wav")
        f0, times = pitch_track(samples)
        voiced = times[f0 > 0] * PCM_RATE
        return samples, round(voiced[0]), round(voiced[-1])

    body, first_voiced, last_voiced = voiced_clip(body_key)
    tail, _, tail_end = voiced_clip(tail_key)
    # The vowel in goe3 also supplies the zero-onset oet example.
    start = max(0, first_voiced - round(.004 * PCM_RATE)) if token == "oet1" else 0
    if coda == "stop":
        body = body[start:min(last_voiced, first_voiced + round(.14 * PCM_RATE))]
        tail = tail[tail_end - round(.012 * PCM_RATE):tail_end + round(.038 * PCM_RATE)]
        overlap = round(.01 * PCM_RATE)
    else:
        body = body[start:last_voiced - round(.045 * PCM_RATE)]
        tail = tail[tail_end - round(.09 * PCM_RATE):tail_end + round(.025 * PCM_RATE)]
        overlap = round(.035 * PCM_RATE)
    blend = np.linspace(0, 1, overlap)
    joined = np.r_[body[:-overlap], body[-overlap:] * (1 - blend) + tail[:overlap] * blend,
                   tail[overlap:]]
    return calibrate(token, joined, middle_pitch)


def publish(expected, songs, *, syllables_only=False):
    sys.path.insert(0, str(APP))
    from generate_audio import make_song, pcm16
    from generate_reading import encode_mulaw

    bank_path = APP / "assets" / "reading-bank.js"
    bank = json.loads(bank_path.read_text(encoding="utf-8").strip().removeprefix(BANK_START).removesuffix(";"))
    rate = bank["rate"]
    female = bank["voices"]["female"]
    if rate != 12000:
        raise ValueError("Expected a 12 kHz syllable bank")
    old = b64decode(female["samples"])
    codes = np.arange(256) ^ 255
    magnitudes = (((codes & 15) << 3) + 132) << ((codes >> 4) & 7)
    decode = np.where(codes & 128, 132 - magnitudes, magnitudes - 132) / 32768
    f0, _ = pitch_track(samples_from_wave(WORK / "fu3.wav"))
    middle_pitch = float(np.clip(np.median(f0[f0 > 0]), 165, 240))
    new_samples = {}
    key_indexes = {key: index for index, key in enumerate(bank["keys"])}
    for token in expected:
        if syllables_only and token in COMPOUND_SYLLABLES:
            new_samples[token] = assemble_syllable(token, middle_pitch)
            continue
        path = WORK / f"{token}.wav"
        if not path.is_file():
            if syllables_only:
                # A correction may change only the official example character
                # (for example, n/那 naa5).  Re-shape the matching syllable
                # already in the current soft-female bank rather than falling
                # back to a different voice or requiring network synthesis.
                index = key_indexes.get(token)
                if index is None:
                    raise ValueError(f"Missing prepared syllable {token}")
                start, end = female["offsets"][index:index + 2]
                source = resample_poly(decode[np.frombuffer(old[start:end], dtype=np.uint8)], 8, 3)
                new_samples[token] = calibrate(token, source, middle_pitch)
                continue
            continue
        try:
            new_samples[token] = calibrate(token, samples_from_wave(path), middle_pitch)
        except ValueError as error:
            if syllables_only or token in {f"fu{tone}" for tone in range(1, 7)}:
                raise
            print(f"Using the shaped offline syllable for {token}: {error}", flush=True)

    encoded = bytearray()
    offsets = [0]
    for index, token in enumerate(bank["keys"]):
        start, end = female["offsets"][index:index + 2]
        if token in new_samples:
            encoded.extend(encode_mulaw(resample_poly(new_samples[token], 3, 8)))
        elif end > start and female.get("preset") != "soft-v2":
            samples = decode[np.frombuffer(old[start:end], dtype=np.uint8)]
            processed = equalize(samples, rate, offline=True) * .88
            encoded.extend(encode_mulaw(np.clip(processed, -.75, .75)))
        else:
            encoded.extend(old[start:end])
        offsets.append(len(encoded))

    staging = WORK / "publish"
    staging.mkdir(exist_ok=True)
    if syllables_only:
        missing = expected.keys() - set(bank["keys"])
        if missing:
            raise ValueError(f"Syllables absent from the bank: {sorted(missing)}")
        female.update(offsets=offsets, samples=b64encode(encoded).decode("ascii"), preset="soft-v2",
                      teachingSyllables=sorted(set(female.get("teachingSyllables", [])) | new_samples.keys()))
        temp = staging / "reading-bank.js"
        temp.write_text(BANK_START + json.dumps(bank, separators=(",", ":")) + ";\n", encoding="utf-8")
        temp.replace(bank_path)
        print(f"Published {len(new_samples)} lightweight female teaching syllables.", flush=True)
        return
    for tone in range(1, 7):
        samples = new_samples[f"fu{tone}"]
        pcm = np.round(np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()
        make_mp3(f"1-2-{tone}", "female", PCM_RATE, pcm, staging)

    ffmpeg = [str(FFMPEG), "-hide_banner", "-v", "error", "-y", "-f", "s16le", "-ar", str(PCM_RATE), "-ac", "1", "-i", "pipe:0"]
    indices = {token: index for index, token in enumerate(bank["keys"])}

    def singing_syllable(text):
        token = "m4" if text == "[['m-4]]" else text
        if token in new_samples:
            signal = new_samples[token]
        else:
            index = indices[token]
            start, end = offsets[index:index + 2]
            if start == end:
                raise ValueError(f"Missing syllable {token} for singing")
            signal = resample_poly(decode[np.frombuffer(encoded[start:end], dtype=np.uint8)], 8, 3)
        return pcm16(signal * 1.15)

    def save_song(clip, samples):
        subprocess.run([*ffmpeg, "-c:a", "libmp3lame", "-b:a", "48k", staging / f"{clip}.mp3"],
                       input=pcm16(samples), check=True)

    for song in songs:
        make_song(song, PCM_RATE, ffmpeg, singing_syllable, save_song)

    female.update(offsets=offsets, samples=b64encode(encoded).decode("ascii"), preset="soft-v2")
    temp = staging / "reading-bank.js"
    temp.write_text(BANK_START + json.dumps(bank, separators=(",", ":")) + ";\n", encoding="utf-8")
    for path in staging.glob("*.mp3"):
        path.replace(APP / "assets" / "audio" / path.name)
    temp.replace(bank_path)
    print(f"Published six teaching cards, {len(songs)} songs and the offline female bank ({len(new_samples)} model syllables).", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=9880)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--jyutping", action="store_true", help="Prepare or publish the Jyutping course syllables")
    args = parser.parse_args()
    allow_loopback_only()
    WORK.mkdir(parents=True, exist_ok=True)
    expected, songs = (jyutping_audio(), []) if args.jyutping else lesson_audio()
    if args.publish:
        publish(expected, songs, syllables_only=args.jyutping)
        return
    if args.jyutping:
        prepare_jyutping(expected)
    else:
        prepare_tokens(expected, args.port)
    print(f"Ready: {len(expected)} teaching syllables.", flush=True)


if __name__ == "__main__":
    main()
