"""Prepare offline course clips with the installed V2 model and verified Jyutping."""

import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import ProxyHandler, Request, build_opener
import wave

from offline import allow_loopback_only
from pronunciation import configure_cantonese
from server import PCM_RATE, smooth_phrase, wav_bytes


APP = Path(__file__).resolve().parents[1]
ROOT = APP / "build" / "sovits"
SOURCE = ROOT / "GPT-SoVITS-20250606v2pro"
OUTPUT = ROOT / "course-audio"
FFMPEG = ROOT / "bin" / "ffmpeg.exe"
OPENER = build_opener(ProxyHandler({}))
PROMPT = "你好呀，早晨。一齊去飲茶。唔該一杯茶。多謝，聽日見。"


def courses(mnemonics_only=False):
    script = '''
      const fs = require("node:fs");
      eval(fs.readFileSync("assets/courses.js", "utf8") +
        "\\nconsole.log(JSON.stringify(process.argv[1] === 'mnemonics' ? toneMnemonics : " +
        "[...cardsById.values(), ...songs.flatMap(song => song.lines)]));");
    '''
    return json.loads(subprocess.check_output(
        ["node", "-e", script, "mnemonics" if mnemonics_only else "courses"], cwd=APP, encoding="utf-8"))


def reference_path(voice):
    path = OUTPUT / f"{voice}-reference.wav"
    if path.exists():
        return path
    suffix = "-female-normal" if voice == "female" else ""
    clips = [APP / "assets" / "audio" / f"song-1-read-{line}{suffix}.mp3" for line in range(1, 5)]
    pcm = b"".join(subprocess.check_output([
        FFMPEG, "-v", "error", "-i", clip, "-ac", "1", "-ar", "32000", "-f", "s16le", "pipe:1",
    ]) for clip in clips)
    path.write_bytes(wav_bytes(pcm))
    return path


def make_mp3(clip_id, voice, rate, pcm, directory=OUTPUT, gain=1):
    args = [FFMPEG, "-v", "error", "-y", "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", "pipe:0",
            "-filter_complex", f"[0:a]volume={gain:.6f},asplit=3[a][normal][b];[a]atempo=0.75[slow];[b]atempo=1.25[fast]"]
    for speed in ("normal", "slow", "fast"):
        name = clip_id if voice == "male" and speed == "normal" else f"{clip_id}-{voice}-{speed}"
        args += ["-map", f"[{speed}]", "-c:a", "libmp3lame", "-b:a", "48k", directory / f"{name}.mp3"]
    subprocess.run(args, input=pcm, check=True)


def synthesize(card, reference):
    request = Request("http://127.0.0.1:9880/tts", data=json.dumps({
        "text": card["text"], "text_lang": "all_yue", "ref_audio_path": str(reference),
        "prompt_text": PROMPT, "prompt_lang": "all_yue", "text_split_method": "cut0",
        "batch_size": 1, "speed_factor": 1, "seed": 24680, "parallel_infer": True,
        "media_type": "wav", "streaming_mode": False,
    }, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    with OPENER.open(request, timeout=120) as reply:
        with wave.open(io.BytesIO(reply.read(1_048_576)), "rb") as wav:
            rate, seconds = wav.getframerate(), wav.getnframes() / wav.getframerate()
            if (wav.getnchannels(), wav.getsampwidth(), rate) != (1, 2, 32000):
                raise ValueError("Unexpected audio format")
            pcm = wav.readframes(wav.getnframes())
    samples = array("h", pcm)
    if not 0.30 <= seconds <= len(card["text"]) + 2 or not samples or max(map(abs, samples)) < 900:
        raise ValueError("Unexpected duration or volume")
    return rate, seconds, pcm


def completed_clips(report, cards):
    if not report.is_file():
        return set()
    records = {item["id"]: item for item in map(json.loads, report.read_text(encoding="utf-8").splitlines())}
    return {card["id"] for card in cards if (item := records.get(card["id"]))
            and item.get("text") == card["text"] and item.get("ping") == card["ping"]}


def publish(cards):
    clips = completed_clips(OUTPUT / "male.jsonl", cards) & completed_clips(OUTPUT / "female.jsonl", cards)
    clips &= {card["id"] for card in cards if not card.get("tone") and not card["id"].startswith("song-1-")}
    if not clips:
        raise ValueError("No reviewed clips are available in both voices")
    staging = OUTPUT / "publish"
    staging.mkdir(exist_ok=True)

    def encode(job):
        clip, voice = job
        name = clip if voice == "male" else f"{clip}-female-normal"
        pcm = subprocess.check_output([
            FFMPEG, "-v", "error", "-xerror", "-i", OUTPUT / f"{name}.mp3", "-ac", "1", "-ar", str(PCM_RATE),
            "-f", "s16le", "pipe:1",
        ])
        pcm = smooth_phrase(FFMPEG, pcm, speed=1, pause=0)
        samples = array("h", pcm)
        rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples))
        if rms < 100:
            raise ValueError(f"Voice clip {name} is too quiet")
        gain = min(32768 * (10 ** (-22 / 20)) / rms, 0.85 * 32768 / max(map(abs, samples)), 2)
        make_mp3(clip, voice, PCM_RATE, pcm, staging, gain)

    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(encode, ((clip, voice) for clip in sorted(clips) for voice in ("male", "female"))))
    for clip in sorted(clips):
        for suffix in ("", "-male-slow", "-male-fast", "-female-normal", "-female-slow", "-female-fast"):
            name = f"{clip}{suffix}.mp3"
            (staging / name).replace(APP / "assets" / "audio" / name)
    print(f"Published {len(clips)} lines ({len(clips) * 6} MP3 files).", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("voice", choices=["male", "female", "publish"])
    args = parser.parse_args()
    allow_loopback_only()
    cards = courses()
    if args.voice == "publish":
        publish(cards)
        return
    OUTPUT.mkdir(exist_ok=True)
    reference = reference_path(args.voice)
    os.chdir(SOURCE)
    sys.path[:0] = [str(SOURCE), str(SOURCE / "GPT_SoVITS")]
    configure_cantonese()
    from text.cantonese import get_jyutping, text_normalize

    completed = OUTPUT / f"{args.voice}.jsonl"
    previous = completed_clips(completed, cards)
    for card in cards:
        clip = card["id"]
        if clip in previous or card.get("tone") or clip.startswith("song-1-"):
            continue
        try:
            normalized = text_normalize(card["text"])
            jyutping = re.findall(r"[a-z]+[1-6]", " ".join(get_jyutping(normalized)))
            if jyutping != card["ping"].split():
                print(f"KEEP {clip}: {jyutping} differs from course Jyutping", flush=True)
                continue
            rate, seconds, pcm = synthesize(card, reference)
            make_mp3(clip, args.voice, rate, pcm)
            with completed.open("a", encoding="utf-8") as report:
                report.write(json.dumps({"id": clip, "text": card["text"], "ping": card["ping"],
                                         "seconds": round(seconds, 3)}, ensure_ascii=False) + "\n")
            print(f"READY {args.voice} {clip}", flush=True)
        except (OSError, RuntimeError, ValueError, wave.Error) as error:
            print(f"KEEP {clip}: {error}", flush=True)


if __name__ == "__main__":
    main()
