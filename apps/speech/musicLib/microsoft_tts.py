"""Optional Microsoft online Cantonese synthesis; never loads a local model."""

import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "vendor" / "microsoft"))
VOICES = {"msMale": "zh-HK-WanLungNeural", "msFemale": "zh-HK-HiuMaanNeural"}
RATES = {"slow": "-25%", "normal": "+0%", "fast": "+25%"}
DELIVERY = {"classroom": 24000, "slides": 44100, "video": 48000}
CACHE = ROOT / "runtime" / "microsoft-cache"
PIPELINE = "edge-7.3.1-yue-v1"
MAX_BYTES = 8 * 1024 * 1024


def settings(text, voice, speed):
    if not isinstance(text, str) or not text.strip() or len(text) > 1200:
        raise ValueError("请填写 1–1200 字的粤语朗读稿。")
    if voice not in VOICES or speed not in RATES:
        raise ValueError("请选择 Microsoft 粤语男女声与有效语速。")
    text = "".join(c for c in text.strip() if ord(c) >= 32 or c in "\n\t")
    if not text or not any(c.isalnum() for c in text):
        raise ValueError("文稿没有可朗读的文字。")
    key = sha256(json.dumps([PIPELINE, text, VOICES[voice], RATES[speed]], ensure_ascii=False).encode()).hexdigest()
    return text, key


def ffmpeg():
    candidate = ROOT.parent.parent / "learning" / "cantonese-app" / "build" / "sovits" / "bin" / "ffmpeg.exe"
    result = str(candidate) if candidate.is_file() else shutil.which("ffmpeg")
    if not result:
        raise RuntimeError("未找到 FFmpeg，无法验证和导出语音。")
    return result


def atomic_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


async def download(text, voice, speed, progress=None):
    import edge_tts
    audio = bytearray()
    request = edge_tts.Communicate(text, VOICES[voice], rate=RATES[speed],
                                   connect_timeout=12, receive_timeout=25)
    async for part in request.stream():
        if part["type"] == "audio":
            audio.extend(part["data"])
            if len(audio) > MAX_BYTES:
                raise ValueError("返回的语音过长，请分段生成。")
            if progress:
                progress(.35, "正在在线合成并接收语音", f"已接收 {len(audio) / 1024:.1f} KB；在线服务未提供总量，接收完毕后继续更新。")
    if len(audio) < 256:
        raise RuntimeError("Microsoft 未返回有效语音。")
    return bytes(audio)


def mp3(text, voice, speed, progress=None):
    from library import lock
    text, key = settings(text, voice, speed)
    path = CACHE / (key + ".mp3")
    if progress:
        progress(.06, "正在检查本地缓存", "按文稿、音色和语速查找已有音频。")
    with lock(CACHE / ".cache.lock"):
        if path.is_file() and 256 <= path.stat().st_size <= MAX_BYTES:
            data = path.read_bytes()
            if data[:3] == b"ID3" or data[0] == 255 and data[1] & 224 == 224:
                os.utime(path, None)
                if progress:
                    progress(.78, "已读取本地缓存", "不需要重新连接在线语音服务。")
                return path, True
        try:
            if progress:
                progress(.12, "正在连接 Microsoft 在线服务", "等待服务返回语音，当前阶段的总用时尚不可知。")
            task = download(text, voice, speed, progress=progress) if progress else download(text, voice, speed)
            data = asyncio.run(asyncio.wait_for(task, timeout=60))
        except (OSError, asyncio.TimeoutError, RuntimeError) as error:
            raise RuntimeError("Microsoft 在线合成连接失败。请检查网络后重试；本地音库及本地模型仍可使用。") from error
        except Exception as error:
            raise RuntimeError("Microsoft 在线服务暂不可用，请稍后重试或使用本地音色。") from error
        # Decode before publishing a cache entry. Interrupted responses never become reusable audio.
        if progress:
            progress(.72, "在线语音已接收，正在验证", "检查返回音频能否完整解码。")
        result = subprocess.run([ffmpeg(), "-v", "error", "-xerror", "-i", "pipe:0", "-f", "null", "-"],
                                input=data, capture_output=True, timeout=20)
        if result.returncode:
            raise RuntimeError("在线服务返回的音频不完整，请重试。")
        atomic_bytes(path, data)
        if progress:
            progress(.80, "在线语音已保存到本地缓存", "开始制作交付格式。")
        entries = sorted(CACHE.glob("*.mp3"), key=lambda item: item.stat().st_mtime)
        total = sum(item.stat().st_size for item in entries)
        for item in entries:
            if total <= 256 * 1024 * 1024:
                break
            if item != path:
                total -= item.stat().st_size
                item.unlink(missing_ok=True)
    return path, False


def generate(text, voice, speed, delivery, destination, *, progress=None):
    from audio import load, measurements
    from text_yue import TEXT_PIPELINE_VERSION
    if delivery not in DELIVERY:
        raise ValueError("交付格式无效。")
    start = perf_counter()
    if progress:
        progress(.02, "正在检查在线合成设置", "验证文稿、音色和交付格式。")
    source, cached = mp3(text, voice, speed, progress=progress)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".wav.tmp")
    try:
        if progress:
            progress(.85, "正在导出 WAV", "调整响度并转换为所选交付采样率。")
        result = subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(source),
            "-af", "loudnorm=I=-18:TP=-1.5:LRA=7", "-ac", "1", "-ar", str(DELIVERY[delivery]),
            "-c:a", "pcm_s16le", "-f", "wav", str(temporary)], capture_output=True, timeout=30)
        if result.returncode:
            raise RuntimeError("WAV 导出失败，请检查 FFmpeg。")
        if progress:
            progress(.94, "WAV 已导出，正在检查音频", "测量时长、电平与削顶情况。")
        signal, rate = load(temporary)
        info = measurements(signal, rate, pitch=False)
        temporary.replace(destination)
        if progress:
            progress(.98, "音频已保存", "等待写入生成报告。")
    finally:
        temporary.unlink(missing_ok=True)
    return {"line": 1, "file": destination.name, "text": text, "text_pipeline": TEXT_PIPELINE_VERSION,
        "provider": "microsoft-online", "voice_id": voice, "voice": VOICES[voice], "speed": speed,
        "cache_hit": cached, "status": "generated", "review_status": "pending", "cer": None,
        "phonemes_forced": False, "elapsed_s": round(perf_counter() - start, 3), **info}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", choices=VOICES, default="msFemale")
    parser.add_argument("--speed", choices=RATES, default="normal")
    parser.add_argument("--text", default="你好，我哋一齊學廣東話。")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.text, args.voice, args.speed, "classroom", args.out), ensure_ascii=False))
