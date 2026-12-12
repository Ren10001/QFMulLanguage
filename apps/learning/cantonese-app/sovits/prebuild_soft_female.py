"""Prepare the female preset's offline course audio with the local model."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from urllib.request import Request
import wave

import numpy as np

from offline import allow_loopback_only
from prebuild_audio import APP, FFMPEG, OPENER, PCM_RATE, ROOT, SOURCE, courses, make_mp3
from pronunciation import configure_cantonese
from soft_female import CLARITY_FILTERS, REFERENCE, SYNTHESIS_OPTIONS, TEMPO, TRANSCRIPT


OUTPUT = ROOT / "soft-female"
PAUSE = 0.65


def generation_signature():
    settings = json.dumps({"transcript": TRANSCRIPT, "options": SYNTHESIS_OPTIONS}, sort_keys=True).encode()
    return hashlib.sha256(REFERENCE.read_bytes() + settings).hexdigest()


def report_for(card, signature):
    return {"text": card["text"], "ping": card["ping"], "reference": signature}


def prepared(card, signature):
    clip = card["id"]
    try:
        report = json.loads((OUTPUT / f"{clip}.json").read_text(encoding="utf-8"))
        return report == report_for(card, signature) and (OUTPUT / f"{clip}.wav").is_file()
    except (FileNotFoundError, ValueError):
        return False


def split_audio(data, cards, minimum=.20):
    with wave.open(io.BytesIO(data), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, PCM_RATE):
            raise ValueError("Unexpected audio format")
        samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
    edges = np.flatnonzero(np.diff(np.r_[True, samples != 0, True]))
    pauses = [(start, end) for start, end in zip(edges[::2], edges[1::2]) if end - start >= PCM_RATE * .60]
    if len(pauses) != len(cards) or pauses[-1][1] != len(samples):
        raise ValueError(f"Expected {len(cards)} clips, found {len(pauses)} audio boundaries")
    result = {}
    previous_end = 0
    for card, (start, end) in zip(cards, pauses):
        pcm = samples[previous_end:start]
        if not PCM_RATE * minimum <= len(pcm) <= PCM_RATE * (len(card["text"]) + 2) or np.max(np.abs(pcm.astype(int))) < 550:
            raise ValueError(f"Invalid audio for {card['id']}")
        result[card["id"]] = pcm.tobytes()
        previous_end = end
    return result


def synthesis_settings(cards, seed):
    # Zero-width spaces preserve individual short cards through the upstream
    # short-segment merger and disappear during Cantonese text normalization.
    lines = []
    for card in cards:
        text = card["text"].rstrip("。？！.!?") + (card["text"][-1] if card["text"][-1] in "？！!?" else "。")
        lines.append(text[:-1].ljust(4, "\u200b") + text[-1])
    return {
        "text": "\n".join(lines), "text_lang": "all_yue", "ref_audio_path": str(REFERENCE),
        "prompt_text": TRANSCRIPT, "prompt_lang": "all_yue", "text_split_method": "cut0",
        "batch_size": len(cards), "split_bucket": False, "parallel_infer": True, "seed": seed,
        "fragment_interval": PAUSE, "media_type": "wav", **SYNTHESIS_OPTIONS,
    }


def synthesize(cards, port, minimum=.20, seed=17251):
    payload = synthesis_settings(cards, seed)
    request = Request(f"http://127.0.0.1:{port}/tts", data=json.dumps(payload, ensure_ascii=False).encode(),
                      headers={"Content-Type": "application/json"})
    with OPENER.open(request, timeout=360) as reply:
        return split_audio(reply.read(16 * 1024 * 1024), cards, minimum)


def save_raw(clips, cards, signature):
    for card in cards:
        clip = card["id"]
        temporary = OUTPUT / f"{clip}.tmp"
        with wave.open(str(temporary), "wb") as target:
            target.setparams((1, 2, PCM_RATE, 0, "NONE", "not compressed"))
            target.writeframes(clips[clip])
        temporary.replace(OUTPUT / f"{clip}.wav")
        temporary.write_text(json.dumps(report_for(card, signature), ensure_ascii=False), encoding="utf-8")
        temporary.replace(OUTPUT / f"{clip}.json")


def encode(card, staging):
    name = card["id"]
    command = [FFMPEG, "-hide_banner", "-nostdin", "-v", "error", "-i", OUTPUT / f"{name}.wav", "-af",
               f"{CLARITY_FILTERS},atempo={TEMPO}", "-f", "s16le", "pipe:1"]
    pcm = subprocess.check_output(command)
    samples = np.frombuffer(pcm, dtype="<i2").astype(float) / 32768
    blocks = samples[:len(samples)//320*320].reshape(-1, 320)
    rms = np.sqrt(np.mean(blocks**2, axis=1))
    active = rms[rms > max(0.002, rms.max() * .05)]
    if not len(active):
        raise ValueError(f"No audible speech in {name}")
    gain = min(10**(-24/20) / np.sqrt(np.mean(active**2)), .72 / np.max(np.abs(samples)), 1.55)
    make_mp3(name, "female", PCM_RATE, pcm, staging, gain)


def publish(cards, signature):
    missing = [card["id"] for card in cards if not prepared(card, signature)]
    if missing:
        raise ValueError("Missing prepared female audio: " + ", ".join(missing))
    staging = OUTPUT / "publish"
    staging.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(lambda card: encode(card, staging), cards))
    for card in cards:
        for speed in ("normal", "slow", "fast"):
            name = f"{card['id']}-female-{speed}.mp3"
            (staging / name).replace(APP / "assets" / "audio" / name)
    print(f"Published {len(cards)} female readings, three speeds each.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=9880)
    parser.add_argument("--batch-size", type=int, default=9)
    parser.add_argument("--legacy", action="store_true", help="Skip readings that differ in the original phonetic frontend")
    parser.add_argument("--mnemonics", action="store_true", help="Prepare or publish only the tone mnemonics")
    parser.add_argument("--male", action="store_true", help="Build the clear, steady male preset")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 16:
        parser.error("batch size must be 1–16")
    global OUTPUT, REFERENCE, TRANSCRIPT, TEMPO, CLARITY_FILTERS, SYNTHESIS_OPTIONS
    if args.male:
        from soft_male import (CLARITY_FILTERS as MALE_FILTERS, REFERENCE as MALE_REFERENCE,
                               SYNTHESIS_OPTIONS as MALE_OPTIONS, TEMPO as MALE_TEMPO,
                               TRANSCRIPT as MALE_TRANSCRIPT)
        OUTPUT = ROOT / "soft-male"
        REFERENCE, TRANSCRIPT = MALE_REFERENCE, MALE_TRANSCRIPT
        TEMPO, CLARITY_FILTERS, SYNTHESIS_OPTIONS = MALE_TEMPO, MALE_FILTERS, MALE_OPTIONS
    allow_loopback_only()
    # The six isolated tone exemplars keep their deliberately level or rising contours.
    cards = courses(mnemonics_only=True)
    if not args.mnemonics:
        cards = [card for card in courses() if not card.get("tone")] + cards
    signature = generation_signature()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if args.publish:
        publish(cards, signature)
        return
    os.chdir(SOURCE)
    sys.path[:0] = [str(SOURCE), str(SOURCE / "GPT_SoVITS")]
    if not args.legacy:
        configure_cantonese()
    from text.cantonese import get_jyutping, text_normalize

    remaining = []
    for card in cards:
        if prepared(card, signature):
            continue
        reading = re.findall(r"[a-z]+[1-6]", " ".join(get_jyutping(text_normalize(card["text"]))))
        if reading != card["ping"].split():
            if args.legacy:
                continue
            raise ValueError(f"Checked Jyutping differs for {card['id']}")
        remaining.append(card)

    def generate(batch):
        try:
            save_raw(synthesize(batch, args.port), batch, signature)
        except (OSError, ValueError, wave.Error, EOFError) as error:
            if len(batch) == 1:
                raise
            print(f"Retrying smaller groups: {error}", flush=True)
            middle = len(batch) // 2
            generate(batch[:middle])
            generate(batch[middle:])
            return
        print("Generated " + ", ".join(card["id"] for card in batch), flush=True)

    remaining.sort(key=lambda card: len(card["text"]))
    for start in range(0, len(remaining), args.batch_size):
        generate(remaining[start:start + args.batch_size])


if __name__ == "__main__":
    main()
