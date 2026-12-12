"""Generate and save the two Microsoft Cantonese learning voices for offline builds."""

import argparse
import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import sleep
from unicodedata import name
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
import wave
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parent
DESTINATION = ROOT / "assets" / "microsoft-audio"
CACHE = ROOT / "build" / "microsoft-speech"
EDGE_RATE = "-10%"
# Edge accepts text and tempo but cannot force a Jyutping pronunciation.
# These examples keep their existing, explicitly annotated offline clips.
EDGE_FALLBACK = {"jp-o5", "jp-la3", "jp-deu6", "jp-lem2", "jp-jen1", "jp-gep6", "jp-pet6", "jp-oet1"}
EDGE_ALTERNATE_TEXT = {"jp-zaang1": "踭"}


def catalog():
    script = """
    const fs = require("node:fs"), vm = require("node:vm");
    const context = vm.createContext({window: {}});
    for (const file of ["courses.js", "jyutping.js", "microsoft-audio.js"]) {
      vm.runInContext(fs.readFileSync("assets/" + file, "utf8"), context);
    }
    process.stdout.write(vm.runInContext(
      "JSON.stringify({voices: Object.values(microsoftVoices), entries: microsoftLearningCatalog()})", context));
    """
    return json.loads(subprocess.check_output(["node", "-e", script], cwd=ROOT, encoding="utf-8"))


def is_han(character):
    return name(character, "").startswith(("CJK UNIFIED IDEOGRAPH", "CJK COMPATIBILITY IDEOGRAPH"))


def ssml(voice, entry):
    # The SAPI zh-HK alphabet uses Jyutping with a space before each tone digit.
    syllables = entry["ping"].split()
    if not syllables or any(not re.fullmatch(r"[a-z]+[1-6]", token) for token in syllables):
        raise ValueError(f"Invalid Jyutping for {entry['id']}")
    text = entry["text"] or "啊" * len(syllables)
    if sum(is_han(char) for char in text) != len(syllables):
        raise ValueError(f"Text and Jyutping counts differ for {entry['id']}")
    pending = iter(syllables)
    pieces = []
    for word in re.findall(r"[^\W\d_]+|[\W\d_]+", text):
        if all(is_han(char) for char in word):
            phones = " ".join(f"{token[:-1]} {token[-1]}" for token in (next(pending) for _ in word))
            pieces.append(f'<phoneme alphabet="sapi" ph="{phones}">{escape(word)}</phoneme>')
        else:
            if any(is_han(char) for char in word):
                raise ValueError(f"Mixed-script word for {entry['id']}")
            pieces.append(escape(word))
    body = "".join(pieces)
    return (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="zh-HK">'
            f'<voice name="{voice}">{body}</voice></speak>').encode("utf-8")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, new_url):
        return None


def synthesize(body, region, key):
    request = Request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", data=body, headers={
        "Ocp-Apim-Subscription-Key": key,
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm",
        "User-Agent": "JijiCantonese-OfflineBuilder",
    })
    opener = build_opener(NoRedirect())
    for attempt in range(4):
        try:
            with opener.open(request, timeout=30) as reply:
                data = reply.read(2_000_000)
            with wave.open(BytesIO(data), "rb") as audio:
                if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, 24000):
                    raise ValueError("Unexpected Azure WAV format")
                samples = audio.readframes(audio.getnframes())
                if len(samples) < 2400 or len(samples) != audio.getnframes() * 2 or not any(samples):
                    raise ValueError("Empty, silent or truncated Azure WAV")
            return data
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise RuntimeError(f"Azure Speech HTTP {error.code}") from None
        except (URLError, TimeoutError):
            if attempt == 3:
                raise RuntimeError("Azure Speech connection failed") from None
        sleep(2 ** attempt)


def encode(audio, stem, ffmpeg, staging):
    command = [ffmpeg, "-nostdin", "-v", "error", "-y", "-i", str(audio)]
    for speed, factor in (("normal", 1.0), ("slow", .75), ("fast", 1.25)):
        target = staging / f"{stem}-{speed}.mp3"
        command.extend(["-af", f"atempo={factor}", "-c:a", "libmp3lame", "-b:a", "48k", str(target)])
    subprocess.run(command, check=True)


async def prepare_edge_audio(jobs, staging):
    import edge_tts

    active = asyncio.Semaphore(5)

    async def download(voice, text, stems):
        signature = sha256(json.dumps([voice, text, EDGE_RATE]).encode()).hexdigest()
        path = CACHE / f"edge-{signature}.mp3"
        if path.is_file() and path.stat().st_size > 512:
            return path, stems
        temp = staging / path.name
        async with active:
            for attempt in range(3):
                try:
                    await edge_tts.Communicate(text, voice, rate=EDGE_RATE, connect_timeout=12, receive_timeout=25).save(str(temp))
                    if temp.stat().st_size <= 512:
                        raise ValueError("Empty audio")
                    temp.replace(path)
                    return path, stems
                except Exception as error:
                    if attempt == 2:
                        raise RuntimeError(f"{stems[0]}: {type(error).__name__}: {error}") from None
                    await asyncio.sleep(2 ** attempt)

    pending = [download(voice, text, stems) for (voice, text), stems in jobs.items()]
    progress = []
    for task in asyncio.as_completed(pending):
        progress.append(await task)
        if len(progress) % 25 == 0:
            print(f"Saved {len(progress)}/{len(jobs)} Microsoft Edge recordings.", flush=True)
    return progress


def build_edge(data, ffmpeg, dry_run):
    jobs = {}
    omitted = Counter()
    for voice in data["voices"]:
        for entry in data["entries"]:
            stem = f"{entry['id']}-{voice['suffix']}"
            if entry["id"] in EDGE_FALLBACK or not entry["text"]:
                omitted[entry["id"]] += 1
                continue
            text = EDGE_ALTERNATE_TEXT.get(entry["id"], entry["text"])
            jobs.setdefault((voice["name"], text), []).append(stem)
    print(f"Edge: {len(jobs)} recordings for {sum(map(len, jobs.values()))} voice entries.", flush=True)
    print("Existing Jyutping audio retained for: " + ", ".join(sorted(omitted)), flush=True)
    if dry_run:
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="edge-staging-", dir=CACHE) as directory:
        staging = Path(directory)
        sources = asyncio.run(prepare_edge_audio(jobs, staging))
        with ThreadPoolExecutor(max_workers=5) as workers:
            tasks = [workers.submit(encode, source, stem, ffmpeg, staging)
                     for source, stems in sources for stem in stems]
            for task in tasks:
                task.result()
        DESTINATION.mkdir(exist_ok=True)
        for clip in staging.glob("*-ms-*.mp3"):
            clip.replace(DESTINATION / clip.name)
    print(f"Saved {3 * sum(map(len, jobs.values()))} offline MP3s.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="validate the full catalog without contacting a speech service")
    parser.add_argument("--edge", action="store_true", help="use the same Edge voices and base tempo as the imported tone lesson")
    parser.add_argument("--ffmpeg", default=str(ROOT / "build" / "sovits" / "bin" / "ffmpeg.exe"))
    args = parser.parse_args()
    data = catalog()
    jobs = {}
    for voice in data["voices"]:
        for entry in data["entries"]:
            stem = f"{entry['id']}-{voice['suffix']}"
            if not re.fullmatch(r"[a-z0-9-]{1,41}", stem):
                raise ValueError(f"Unsupported Android clip name: {stem}")
            jobs.setdefault(ssml(voice["name"], entry), []).append(stem)
    print(f"{len(data['entries'])} readings per voice, {len(jobs)} distinct synthesis requests before caching.", flush=True)
    if args.edge:
        build_edge(data, args.ffmpeg, args.dry_run)
        return
    if args.dry_run:
        return
    region = os.environ.get("AZURE_SPEECH_REGION", "").strip().lower()
    key = os.environ.get("AZURE_SPEECH_KEY", "").strip()
    if not re.fullmatch(r"[a-z0-9]{2,40}", region) or not key:
        parser.error("Set AZURE_SPEECH_REGION and AZURE_SPEECH_KEY for your Azure Speech resource.")
    CACHE.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="staging-", dir=CACHE) as directory:
        staging = Path(directory)

        def prepare(job):
            body, stems = job
            path = CACHE / (sha256(body).hexdigest() + ".wav")
            if not path.exists():
                temp = staging / path.name
                try:
                    temp.write_bytes(synthesize(body, region, key))
                except (RuntimeError, ValueError, wave.Error) as error:
                    raise RuntimeError(f"{stems[0]}: {error}") from None
                temp.replace(path)
            for stem in stems:
                encode(path, stem, args.ffmpeg, staging)

        with ThreadPoolExecutor(max_workers=3) as workers:
            for count, _ in enumerate(workers.map(prepare, jobs.items()), 1):
                if count % 25 == 0:
                    print(f"Prepared {count}/{len(jobs)} audio requests.", flush=True)
        DESTINATION.mkdir(exist_ok=True)
        for clip in staging.glob("*.mp3"):
            clip.replace(DESTINATION / clip.name)
    print(f"Saved both offline voices ({6 * len(data['entries'])} MP3 files).")


if __name__ == "__main__":
    main()
