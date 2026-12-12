"""Authenticated loopback companion for the desktop learning app."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
from urllib.parse import urlsplit

from microsoft_tts import ROOT, mp3

SESSION = ROOT / "runtime" / "microsoft-session.json"
APP = ROOT.parent.parent / "learning" / "cantonese-app" / "assets" / "index.html"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def allowed(self):
        return self.headers.get("Origin") in (None, "null", self.server.origin)

    def reply(self, status, data, mime="application/json", cached=None):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        if self.allowed() and self.headers.get("Origin"):
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "no-store")
        if cached is not None:
            self.send_header("X-Yue-Cache", "hit" if cached else "miss")
            self.send_header("Access-Control-Expose-Headers", "X-Yue-Cache")
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        if not self.allowed():
            return self.reply(403, {"error": "来源不允许。"})
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self.headers.get("Origin", "null"))
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"service": "yue-microsoft", "protocol": 1})
        self.reply(404, {"error": "接口不存在。"})

    def do_POST(self):
        if not self.allowed() or not secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + self.server.token):
            return self.reply(403, {"error": "请从启动器重新打开学习页面。"})
        if self.path != "/api/speech":
            return self.reply(404, {"error": "接口不存在。"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16000:
                raise ValueError("请求过长或为空。")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("请求格式无效。")
            audio, cached = mp3(body.get("text"), body.get("voice"), body.get("speed"))
            self.reply(200, audio.read_bytes(), "audio/mpeg", cached=cached)
        except (ValueError, TypeError):
            self.reply(400, {"error": "请检查文稿、Microsoft 音色和语速。"})
        except RuntimeError as error:
            self.reply(503, {"error": str(error)})
        except OSError:
            self.reply(503, {"error": "在线合成或缓存保存失败，请重试。"})


def start_bridge(port=8875):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    server.origin = f"http://127.0.0.1:{server.server_port}"
    server.token = secrets.token_urlsafe(32)
    from library import write_json
    write_json(SESSION, {"origin": server.origin, "token": server.token})
    threading.Thread(target=server.serve_forever, daemon=True, name="MicrosoftBridge").start()
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open-app", action="store_true")
    args = parser.parse_args()
    server = None
    try:
        server = start_bridge()
        token = server.token
    except OSError:
        from urllib.request import build_opener, ProxyHandler
        with build_opener(ProxyHandler({})).open("http://127.0.0.1:8875/health", timeout=3) as response:
            if json.load(response).get("service") != "yue-microsoft":
                raise RuntimeError("8875 端口被其他程序占用。")
        token = json.loads(SESSION.read_text(encoding="utf-8"))["token"]
    if args.open_app:
        import webbrowser
        webbrowser.open(APP.as_uri() + "#microsoft=" + token)
    if server:
        print("Microsoft 在线合成已启动；生成新文字需联网。请保持此窗口运行。", flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            server.shutdown()
