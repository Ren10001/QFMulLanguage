"""Optional authenticated LAN gateway for the Android studio. Disabled until enabled in the PC UI."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import re
import secrets
import socket
from threading import Lock, Thread
from time import monotonic
from urllib.parse import urlsplit

from library import OUTPUTS, index

_server = None
_manager_lock = Lock()


class Gateway(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address):
        super().__init__(address, Handler)
        self.token = secrets.token_urlsafe(24)
        self.jobs = {}
        self.jobs_lock = Lock()
        self.busy = False

    def create_job(self, body):
        from text_yue import normalize
        text = normalize(body.get("text", ""))
        if not text or len(text) > 1000:
            raise ValueError("请填写 1–1000 字的粤语文稿。")
        selected = next((v for v in index()["voices"] if v["id"] == body.get("voice_id") and v["status"] != "retired"), None)
        if not selected:
            raise ValueError("请选择电脑声音库中的音色。")
        draft = body.get("allow_draft") is True
        if selected["status"] == "draft" and not draft:
            raise ValueError("此音色尚未质检，请明确勾选「允许草稿试听」。")
        from engine import preflight
        state = preflight()
        if not state["synthesis_ready"]:
            if state["missing"]:
                raise ValueError("电脑本地模型文件不全，请在电脑工作台检查。")
            raise ValueError(f"电脑可用内存 {state['available_gib']:.2f} GiB，低于本地模型门槛 {state['minimum_gib']:.1f} GiB；可改用在线合成。")
        with self.jobs_lock:
            if self.busy:
                raise ValueError("电脑正在处理另一项手机合成任务，请稍后重试。")
            self.busy = True
            job_id = secrets.token_hex(16)
            self.jobs[job_id] = {"id": job_id, "status": "running", "percent": 0, "stage": "准备电脑本地合成", "detail": "", "started": monotonic()}
            finished = [key for key, value in self.jobs.items() if value["status"] != "running"]
            for key in finished[:-15]:
                self.jobs.pop(key, None)

        def run():
            def progress(value, stage, detail=""):
                with self.jobs_lock:
                    self.jobs[job_id].update(percent=max(self.jobs[job_id]["percent"], min(99, round(value * 100))), stage=stage, detail=detail)
            try:
                from webui import synthesize
                audio, metrics, report = synthesize(text, selected["id"], 0, True, "natural", "classroom",
                                                    draft=draft, progress_callback=progress)
                with self.jobs_lock:
                    self.jobs[job_id].update(status="done", percent=100, stage="合成完成", detail="电脑生成的 WAV 已就绪。", audio=audio, report=report)
            except Exception as error:
                with self.jobs_lock:
                    self.jobs[job_id].update(status="error", stage="生成未完成", detail=str(error))
            finally:
                with self.jobs_lock:
                    self.busy = False
        Thread(target=run, daemon=True, name="MobileLocalSynthesis").start()
        return job_id


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, code, value, mime="application/json"):
        data = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (OSError, BrokenPipeError):
            pass

    def authorized(self):
        return secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + self.server.token)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health":
            return self.reply(200, {"service": "yue-studio-mobile", "protocol": 1})
        if not self.authorized():
            return self.reply(401, {"error": "配对码不正确，请在电脑工作台重新复制。"})
        if path == "/api/voices":
            from engine import preflight
            voices = [{"id": v["id"], "name": v["name"], "status": v["status"]} for v in index()["voices"] if v["status"] != "retired"]
            state = preflight()
            return self.reply(200, {"voices": voices, "ready": state["synthesis_ready"], "available_gib": state["available_gib"], "minimum_gib": state["minimum_gib"]})
        match = re.fullmatch(r"/api/jobs/([a-f0-9]{32})(/audio)?", path)
        if not match:
            return self.reply(404, {"error": "接口不存在。"})
        with self.server.jobs_lock:
            job = dict(self.server.jobs.get(match[1], {}))
        if not job:
            return self.reply(404, {"error": "任务不存在或电脑服务已重新启动。"})
        if match[2]:
            from pathlib import Path
            audio = Path(job.get("audio", ""))
            if job["status"] != "done" or not audio.is_file() or not audio.resolve().is_relative_to(OUTPUTS.resolve()):
                return self.reply(409, {"error": "音频尚未就绪。"})
            return self.reply(200, audio.read_bytes(), "audio/wav")
        return self.reply(200, {key: value for key, value in job.items() if key not in ("audio", "report", "started")} | {"elapsed_s": int(monotonic() - job["started"])})

    def do_POST(self):
        if not self.authorized():
            return self.reply(401, {"error": "配对码不正确。"})
        if self.path != "/api/jobs":
            return self.reply(404, {"error": "接口不存在。"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16000:
                raise ValueError("请求过长或为空。")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError("请求格式不正确。")
            job_id = self.server.create_job(body)
            self.reply(202, {"id": job_id})
        except (ValueError, TypeError) as error:
            self.reply(400, {"error": str(error)})
        except Exception:
            self.reply(503, {"error": "电脑无法启动任务，请检查工作台状态。"})


def connection_info():
    if not _server:
        return "手机连接尚未开启。", "", ""
    addresses = {item[4][0] for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    addresses = sorted(value for value in addresses if ipaddress.ip_address(value).is_private and not ipaddress.ip_address(value).is_loopback)
    urls = [f"http://{value}:{_server.server_port}" for value in addresses]
    return "手机连接已开启。手机与电脑须在同一可信局域网；请在手机 App 的电脑本地模型设置中填写地址与配对码。", "\n".join(urls) or f"http://电脑局域网IP:{_server.server_port}", _server.token


def enable():
    global _server
    with _manager_lock:
        if not _server:
            _server = Gateway(("0.0.0.0", 8876))
            Thread(target=_server.serve_forever, daemon=True, name="StudioMobileGateway").start()
    return connection_info()


def disable():
    global _server
    with _manager_lock:
        server, _server = _server, None
    if server:
        server.shutdown()
        server.server_close()
    return connection_info()
