"""Import the paired WanLung and HiuMaan recordings listed in 清单.csv."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
from shutil import copyfile
import subprocess
from tempfile import TemporaryDirectory

from generate_microsoft_audio import ROOT, encode


def expected_readings():
    script = """
    const fs = require("node:fs");
    const vm = require("node:vm");
    const context = vm.createContext({});
    vm.runInContext(fs.readFileSync("assets/courses.js", "utf8"), context);
    process.stdout.write(vm.runInContext("JSON.stringify([...toneRecordings])", context));
    """
    content = subprocess.check_output(["node", "-e", script], cwd=ROOT, encoding="utf-8")
    return {clip: entry["text"] for clip, entry in json.loads(content)}


def read_recordings(source):
    voices = {"hiu": ("HiuMaan", "女", "ms-female"), "lung": ("WanLung", "男", "ms-male")}
    readings = expected_readings()
    expected = {f"{clip}-{suffix}" for clip in readings for _, _, suffix in voices.values()}
    jobs = {}
    with (source / "清单.csv").open(encoding="utf-8-sig", newline="") as index:
        for row in csv.DictReader(index):
            voice = row["语音"]
            name, gender, suffix = voices[voice]
            clip = "tone-recording-" + row["键名"].replace("_", "-")
            stem = f"{clip}-{suffix}"
            file = (source / row["文件"]).resolve(strict=True)
            if (stem not in expected or stem in jobs or readings[clip] != row["文字"]
                    or (name, gender) != (row["发音人"], row["性别"])
                    or file.parent != source / voice or file.suffix.lower() != ".mp3"
                    or file.stat().st_size != int(row["字节"]) or file.stat().st_size == 0):
                raise ValueError(f"Recording does not match the manifest: {row['文件']}")
            jobs[stem] = file
    if jobs.keys() != expected:
        raise ValueError(f"Missing recordings: {', '.join(sorted(expected - jobs.keys()))}")
    return jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="MP3 directory containing 清单.csv and the two voice folders")
    parser.add_argument("--ffmpeg", default=str(ROOT / "build/sovits/bin/ffmpeg.exe"))
    args = parser.parse_args()
    jobs = read_recordings(args.source.resolve(strict=True))
    destination = ROOT / "assets" / "tone-recordings"
    with TemporaryDirectory(prefix="tone-recordings-", dir=ROOT / "build") as folder:
        staging = Path(folder)

        def prepare(job):
            stem, source = job
            encode(source, stem, args.ffmpeg, staging)
            copyfile(source, staging / f"{stem}-normal.mp3")

        with ThreadPoolExecutor(max_workers=4) as workers:
            list(workers.map(prepare, jobs.items()))
        destination.mkdir(exist_ok=True)
        for clip in staging.glob("*.mp3"):
            clip.replace(destination / clip.name)
    print(f"Imported {len(jobs)} original recordings, {len(jobs) * 3} clips at three speeds.")


if __name__ == "__main__":
    main()
