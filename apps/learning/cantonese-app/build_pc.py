"""Prepare the bundled desktop or Android audio."""

import argparse
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess

from sovits.audio_levels import adjust_pcm_level


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
MICROSOFT_INDEX = "window.YueMicrosoftClips = [];"


def template_with_clips(sources):
    html = (ROOT / "index.template.html").read_text(encoding="utf-8")
    names = {clip.stem for clip in sources}
    microsoft = sorted(name for name in names if re.search(r"-ms-(?:male|female)-(?:slow|normal|fast)$", name))
    return html.replace(MICROSOFT_INDEX, f"window.YueMicrosoftClips = {json.dumps(microsoft)};")


def encode_clip(clip, ffmpeg, rate, fallback=None):
    pcm = subprocess.check_output([
        ffmpeg, "-v", "error", "-xerror", "-i", str(clip), "-ac", "1",
        "-ar", str(rate), "-f", "s16le", "pipe:1",
    ])
    if not pcm:
        raise ValueError(f"Invalid PCM for {clip.name}")
    args = [ffmpeg, "-v", "error", "-y", "-f", "s16le", "-ac", "1", "-ar", str(rate), "-i", "pipe:0"]
    if fallback is None:
        args += ["-f", "mulaw", "pipe:1"]
    else:
        # Use the same louder master for AudioTrack and the Android MP3 fallback.
        args += [
            "-filter_complex", "[0:a]volume=4dB,alimiter=limit=0.84:level=false:latency=true,asplit=2[pcm][mp3]",
            "-map", "[pcm]", "-f", "mulaw", "pipe:1",
            "-map", "[mp3]", "-c:a", "libmp3lame", "-b:a", "48k", "-f", "mp3", str(fallback),
        ]
    return subprocess.check_output(args, input=adjust_pcm_level(pcm, rate))


def build_android_audio(sources, ffmpeg, destination):
    destination.mkdir(parents=True, exist_ok=True)
    fallback = destination.with_name("audio")
    fallback.mkdir(parents=True, exist_ok=True)

    def save_clip(clip):
        output = destination / f"{clip.stem}.ulaw"
        temp = output.with_suffix(".tmp")
        mp3 = fallback / clip.name
        mp3_temp = mp3.with_suffix(".tmp")
        temp.write_bytes(encode_clip(clip, ffmpeg, 24000, mp3_temp))
        temp.replace(output)
        mp3_temp.replace(mp3)

    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in pool.map(save_clip, sources):
            pass
    expected = {clip.stem for clip in sources}
    for output in destination.glob("*.ulaw"):
        if output.stem not in expected:
            output.unlink()
    for output in fallback.glob("*.mp3"):
        if output.stem not in expected:
            output.unlink()
    print(f"Android audio built with {len(sources)} offline clips.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ffmpeg", help="FFmpeg executable path")
    parser.add_argument("--android-pcm", type=Path, help="output directory for 24 kHz Android clips and sibling MP3 fallback")
    args = parser.parse_args()
    sources = sorted(clip for directory in ("audio", "microsoft-audio", "tone-recordings")
                     for clip in (ASSETS / directory).glob("*.mp3"))
    if not sources:
        raise ValueError("No audio clips found")
    if args.android_pcm is not None:
        build_android_audio(sources, args.ffmpeg, args.android_pcm)
        args.android_pcm.with_name("index.html").write_text(template_with_clips(sources), encoding="utf-8")
        return
    html = template_with_clips(sources)
    style = (ASSETS / "style.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>\n{style}</style>")
    scripts = re.findall(r'<script defer src="([^"]+)"></script>', html)
    html = re.sub(r'  <script defer src="[^"]+"></script>\n', "", html)

    def encode_desktop_clip(clip):
        pcm = encode_clip(clip, args.ffmpeg, 16000)
        return clip.stem, b64encode(pcm).decode("ascii")

    with ThreadPoolExecutor(max_workers=4) as pool:
        clips = dict(pool.map(encode_desktop_clip, sources))
    data = json.dumps(clips, separators=(",", ":"))
    notices = "\n\n".join(
        f"{path.name}\n{path.read_text(encoding='utf-8')}" for path in sorted((ASSETS / "vendor").glob("*.LICENSE.txt"))
    )
    inline = f'<!-- Third-party licenses\n{notices}\n-->\n<script type="application/json" id="desktop-clips">{data}</script>'
    for media in sorted((ASSETS / "song-media").glob("*.mp4")):
        video = b64encode(media.read_bytes()).decode("ascii")
        inline += f'\n<script type="application/octet-stream" id="desktop-video-{media.stem}">{video}</script>'
    for script in (ROOT / "desktop-audio.js", ROOT / "sovits/local-speech.js", *(ASSETS / name for name in scripts)):
        code = script.read_text(encoding="utf-8")
        code = re.sub(r"</script", r"<\\/script", code, flags=re.IGNORECASE)
        inline += f"\n<script>\n{code}\n</script>"
    html = html.replace("</body>", f"{inline}\n</body>")

    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    temp = build / "desktop.html"
    temp.write_text(html, encoding="utf-8")
    temp.replace(ASSETS / "index.html")
    print(f"Desktop HTML built with {len(clips)} embedded clips.")


if __name__ == "__main__":
    main()
