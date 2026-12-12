"""Loopback bridge from the learning app to the official GPT-SoVITS v2 API."""

import argparse
from array import array
import base64
import binascii
import hashlib
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
from threading import Lock
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener
import wave

from audio_levels import adjust_pcm_level
from pronunciation import RULES
from soft_female import CLARITY_FILTERS, PRESET, REFERENCE, SYNTHESIS_OPTIONS, TEMPO, TRANSCRIPT


SLOTS = ("male", "female")
MAX_REFERENCE = 8 * 1024 * 1024
MAX_REPLY = 16 * 1024 * 1024
MAX_CACHE = 64 * 1024 * 1024
PCM_RATE = 32000
CACHE_VERSION = b"gpt-sovits-v2-20250606v2pro-smooth-v2-volume-v1\0"
APP = Path(__file__).resolve().parents[1]


def wav_bytes(pcm):
    with io.BytesIO() as buffer:
        with wave.open(buffer, "wb") as wav:
            wav.setparams((1, 2, PCM_RATE, 0, "NONE", "not compressed"))
            wav.writeframes(pcm)
        return buffer.getvalue()


def speech_phrases(text):
    sentences = re.split(r"(?<=[。！？!?；;])|(?<=\.)(?!\d)|[\r\n]+", text)
    for sentence in sentences:
        remaining = sentence.strip()
        while len(remaining) > 36:
            comma = max(remaining.rfind(mark, 12, 37) for mark in "，,、：: ")
            split = comma + 1 if comma >= 0 else 36
            phrase = remaining[:split].strip()
            if any(character.isalnum() for character in phrase):
                yield phrase, 0.12
            remaining = remaining[split:].lstrip()
        if any(character.isalnum() for character in remaining):
            if remaining.endswith(("；", ";")):
                yield remaining[:-1] + "。", 0.16
            else:
                yield remaining, 0.22


def smooth_phrase(ffmpeg, pcm, speed, pause, soft_female=False):
    filters = [CLARITY_FILTERS] if soft_female else ["highpass=f=65", "equalizer=f=4600:t=o:w=1:g=-3.5"]
    if soft_female:
        speed *= TEMPO
    if speed != 1:
        filters.append(f"atempo={speed}")
    limit = 0.72 if soft_female else 0.9
    filters.append(f"alimiter=limit={limit}:level=false:latency=true")
    processed = subprocess.check_output([
        ffmpeg, "-hide_banner", "-v", "error", "-f", "s16le", "-ar", str(PCM_RATE), "-ac", "1",
        "-i", "pipe:0", "-af", ",".join(filters), "-f", "s16le", "pipe:1",
    ], input=pcm, timeout=12)
    samples = array("h", adjust_pcm_level(processed, PCM_RATE, reduce_loud=soft_female))
    fade = min(PCM_RATE * 6 // 1000, len(samples) // 2)
    for index in range(fade):
        weight = index / fade
        samples[index] = round(samples[index] * weight)
        samples[-1 - index] = round(samples[-1 - index] * weight)
    return samples.tobytes() + bytes(round(PCM_RATE * pause) * 2)


class Bridge(ThreadingHTTPServer):
    def __init__(self, address, runtime, upstream_port, ffmpeg):
        super().__init__(address, Handler)
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.api = f"http://127.0.0.1:{upstream_port}"
        self.references = runtime / "references"
        self.references.mkdir(parents=True, exist_ok=True)
        self.cache = runtime / "speech-cache"
        self.cache.mkdir(parents=True, exist_ok=True)
        self.token = secrets.token_urlsafe(32)
        self.ffmpeg = ffmpeg
        self.cache_version = CACHE_VERSION + hashlib.sha256(RULES.read_bytes()).digest()
        self.lock = Lock()
        self.opener = build_opener(ProxyHandler({}))

    def reference(self, slot):
        try:
            record = json.loads((self.references / f"{slot}.json").read_text(encoding="utf-8"))
            name = record["file"]
            if not re.fullmatch(r"(?:male|female)-[a-f0-9]{20}\.wav", name):
                return None
            if not (self.references / name).is_file():
                return None
            return record
        except (FileNotFoundError, ValueError, KeyError, TypeError):
            return None

    def save_reference(self, slot, transcript, wav, source):
        digest = hashlib.sha256(wav).hexdigest()[:20]
        name = f"{slot}-{digest}.wav"
        target = self.references / name
        previous = self.reference(slot)
        if not target.exists():
            target.write_bytes(wav)
        temp = self.references / f"{slot}.json.tmp"
        temp.write_text(json.dumps({"file": name, "text": transcript, "source": source}, ensure_ascii=False), encoding="utf-8")
        temp.replace(self.references / f"{slot}.json")
        if previous and previous["file"] != name:
            (self.references / previous["file"]).unlink(missing_ok=True)

    def health(self):
        ready = False
        try:
            with self.opener.open(self.api + "/openapi.json", timeout=2) as response:
                ready = "/tts" in json.load(response).get("paths", {})
        except (OSError, ValueError):
            pass
        refs = {}
        for slot in SLOTS:
            record = self.reference(slot)
            refs[slot] = record["source"] if record else None
        return {"ready": ready, "voices": refs, "protocol": 6}

    def cached_audio(self, file):
        try:
            if file.stat().st_size <= MAX_REPLY:
                data = file.read_bytes()
                if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
                    os.utime(file, None)
                    return data
        except OSError:
            pass
        return None

    def save_cached_audio(self, file, audio):
        temporary = file.with_suffix(".tmp")
        try:
            temporary.write_bytes(audio)
            temporary.replace(file)
            entries = [(item, item.stat()) for item in self.cache.glob("*.wav")]
            size = sum(stat.st_size for _, stat in entries)
            for item, stat in sorted(entries, key=lambda entry: entry[1].st_mtime):
                if size <= MAX_CACHE:
                    break
                item.unlink()
                size -= stat.st_size
        except OSError:
            pass  # A full or read-only cache should never prevent playback.

    def seed_demo_voices(self):
        female = self.reference("female")
        if not female or female["source"] == "内置合成参考":
            self.save_reference("female", TRANSCRIPT, REFERENCE.read_bytes(), PRESET)
        if self.reference("male"):
            return
        transcript = "你好呀，早晨。一齊去飲茶。唔該一杯茶。多謝，聽日見。"
        chunks = []
        for line in range(1, 5):
            clip = APP / "assets" / "audio" / f"song-1-read-{line}.mp3"
            chunks.append(subprocess.check_output(
                [self.ffmpeg, "-v", "error", "-i", str(clip), "-ac", "1", "-ar", "32000", "-f", "s16le", "pipe:1"],
                timeout=15,
            ))
        pcm = b"".join(chunks)
        if not 3 <= len(pcm) / 64000 <= 10:
            raise ValueError("Invalid built-in reference audio duration")
        self.save_reference("male", transcript, wav_bytes(pcm), "内置合成参考")


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        if str(code).startswith("5"):
            super().log_request(code, size)

    def allowed(self):
        return self.headers.get("Host") == self.server.origin.removeprefix("http://") and self.headers.get("Origin") in (None, "null", self.server.origin)

    def authorized(self):
        supplied = self.headers.get("Authorization", "").encode("utf-8")
        return self.allowed() and secrets.compare_digest(supplied, ("Bearer " + self.server.token).encode("ascii"))

    def begin_payload(self, status, mime, length=None, cache=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        if length is not None:
            self.send_header("Content-Length", str(length))
        if cache:
            self.send_header("X-Voice-Cache", cache)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if self.headers.get("Origin") == "null" and self.allowed():
            self.send_header("Access-Control-Allow-Origin", "null")
            self.send_header("Vary", "Origin")
        self.end_headers()

    def send_payload(self, status, mime, body, cache=None):
        self.begin_payload(status, mime, len(body), cache)
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, status, value):
        self.send_payload(status, "application/json; charset=utf-8", json.dumps(value, ensure_ascii=False).encode())

    def do_OPTIONS(self):
        if not self.allowed() or self.path not in ("/api/health", "/api/speech", "/api/reference"):
            self.send_json(403, {"error": "请求来源不在本机应用范围。"})
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self.headers.get("Origin", self.server.origin))
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Vary", "Origin")
        self.end_headers()

    def do_GET(self):
        if self.path == "/" and self.allowed():
            self.send_payload(200, "text/html; charset=utf-8", (APP / "assets/index.html").read_bytes())
        elif self.path == "/api/health" and self.authorized():
            self.send_json(200, self.server.health())
        else:
            self.send_json(404, {"error": "请从启动脚本打开本机语音页面。"})

    def do_POST(self):
        if not self.authorized():
            self.send_json(403, {"error": "请从启动脚本重新打开应用。"})
            return
        if self.path not in ("/api/reference", "/api/speech"):
            self.send_json(404, {"error": "接口不存在。"})
            return
        limit = (MAX_REFERENCE * 4 // 3 + 4096) if self.path == "/api/reference" else 8192
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= limit:
                raise ValueError("请求内容过大或为空。")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or payload.get("voice") not in SLOTS:
                raise ValueError("请选择男声或女声。")
            if not self.server.lock.acquire(blocking=False):
                self.send_json(409, {"error": "本机模型正在处理上一项请求，请稍后再试。"})
                return
            try:
                if self.path == "/api/reference":
                    self.update_reference(payload)
                else:
                    self.synthesize(payload)
            finally:
                self.server.lock.release()
        except (ValueError, TypeError, binascii.Error) as error:
            self.send_json(400, {"error": str(error)})

    def update_reference(self, payload):
        transcript = payload.get("text", "")
        if not isinstance(transcript, str) or not 2 <= len(transcript.strip()) <= 180:
            raise ValueError("请填写参考音频中实际说出的粤语，长度为 2–180 字。")
        data = base64.b64decode(payload.get("audio", ""), validate=True)
        if not 0 < len(data) <= MAX_REFERENCE:
            raise ValueError("请选择小于 8 MB 的参考录音。")
        try:
            converted = subprocess.run(
                [self.server.ffmpeg, "-hide_banner", "-v", "error", "-protocol_whitelist", "pipe",
                 "-i", "pipe:0", "-vn", "-ac", "1", "-ar", "32000", "-t", "10.1", "-f", "s16le", "pipe:1"],
                input=data, capture_output=True, check=True, timeout=20,
            ).stdout
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError("无法读取这段录音。请使用常见的 WAV、MP3 或 M4A 文件。") from error
        seconds = len(converted) / 64000
        if not 3 <= seconds <= 10:
            raise ValueError("参考音频长度需要在 3–10 秒。")
        self.server.save_reference(payload["voice"], transcript.strip(), wav_bytes(converted), "录音参考")
        self.send_json(200, {"seconds": round(seconds, 2)})

    def synthesize(self, payload):
        text = payload.get("text", "")
        speed = payload.get("speed", 1)
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 300:
            raise ValueError("GPT-SoVITS 每次可朗读 1–300 字。")
        if type(speed) not in (int, float) or speed not in (0.75, 1, 1.25):
            raise ValueError("请选择支持的朗读语速。")
        reference = self.server.reference(payload["voice"])
        if not reference:
            raise ValueError("请先添加这档音色的粤语参考录音。")
        soft_female = payload["voice"] == "female" and reference["source"] == PRESET
        settings = {
            "text": text.strip(), "text_lang": "all_yue",
            "ref_audio_path": str(self.server.references / reference["file"]),
            "prompt_text": reference["text"], "prompt_lang": "all_yue",
            "text_split_method": "cut0", "batch_size": 1, "speed_factor": 1,
            "parallel_infer": False, "fragment_interval": 0.01, "media_type": "wav",
        }
        if soft_female:
            settings.update(SYNTHESIS_OPTIONS, parallel_infer=True)
        # The reference name contains its audio hash. The transcript, speed and
        # other synthesis settings are also part of the key.
        identity = {**settings, "speed_factor": speed}
        key = hashlib.sha256(self.server.cache_version + json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        cached = self.server.cache / (key + ".wav")
        if (audio := self.server.cached_audio(cached)) is not None:
            self.send_payload(200, "audio/wav", audio, "hit")
            return
        stream = payload.get("stream") is True
        started = False

        def send_frame(frame):
            self.wfile.write(json.dumps(frame, ensure_ascii=False).encode() + b"\n")
            self.wfile.flush()

        def fail(message, status=503):
            if started:
                send_frame({"error": message})
            else:
                self.send_json(status, {"error": message})

        try:
            pcm = bytearray()
            for phrase, pause in speech_phrases(settings["text"]):
                chunk = self.synthesize_phrase({**settings, "text": phrase}, speed, pause, soft_female)
                if len(pcm) + len(chunk) > MAX_REPLY - 44:
                    fail("生成的音频过长，请分段朗读。", 400)
                    return
                pcm.extend(chunk)
                if stream:
                    if not started:
                        self.begin_payload(200, "application/x-ndjson", cache="miss")
                        started = True
                    send_frame({"pcm": base64.b64encode(chunk).decode("ascii")})
            if not pcm:
                fail("请输入可以朗读的文字。", 400)
                return
            audio = wav_bytes(pcm)
            self.server.save_cached_audio(cached, audio)
            if stream:
                send_frame({"done": True})
            else:
                self.send_payload(200, "audio/wav", audio, "miss")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (OSError, ValueError, HTTPException, wave.Error, EOFError, subprocess.SubprocessError) as error:
            self.log_error("Speech synthesis failed: %s", type(error).__name__)
            try:
                if isinstance(error, HTTPError):
                    fail("GPT-SoVITS 合成失败。请核对参考录音及对应文字。", 502)
                else:
                    fail("本机语音生成中断。请检查服务或稍后再试。")
            except (BrokenPipeError, ConnectionResetError):
                pass

    def synthesize_phrase(self, settings, speed, pause, soft_female=False):
        request = Request(self.server.api + "/tts", data=json.dumps(settings, ensure_ascii=False).encode(),
                          headers={"Content-Type": "application/json"})
        with self.server.opener.open(request, timeout=180) as reply:
            data = reply.read(MAX_REPLY + 1)
        if len(data) > MAX_REPLY:
            raise ValueError("Oversized phrase audio")
        with wave.open(io.BytesIO(data), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, PCM_RATE):
                raise ValueError("Unexpected phrase audio format")
            frames = wav.getnframes()
            pcm = wav.readframes(frames)
        # The model appends 10 ms of silence. Replace it with a pause matched
        # to the punctuation and fade each independently synthesized phrase.
        tail = 2 * PCM_RATE // 100
        if len(pcm) != frames * 2 or len(pcm) <= tail or not any(pcm):
            raise ValueError("Empty phrase audio")
        return smooth_phrase(self.server.ffmpeg, pcm[:-tail], speed, pause, soft_female)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--port", type=int, default=9881)
    parser.add_argument("--upstream-port", type=int, default=9880)
    args = parser.parse_args()
    with Bridge(("127.0.0.1", args.port), args.runtime.resolve(), args.upstream_port, str(args.ffmpeg.resolve())) as server:
        server.seed_demo_voices()
        (args.runtime / "session.txt").write_text(server.token, encoding="ascii")
        print("Local GPT-SoVITS bridge listening on " + server.origin, flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
