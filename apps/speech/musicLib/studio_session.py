"""Keep browser event bindings aligned with the running Gradio interface."""

from hashlib import sha256
import json
from pathlib import Path

from starlette.responses import JSONResponse

ROOT = Path(__file__).resolve().parent
HEADER = "x-musiclib-ui-version"
STALE_NOTICE = "工作台已更新，当前页面的按钮接口已过期。请保留文稿并刷新页面后重试。"


def revision():
    return sha256(b"\0".join((ROOT / name).read_bytes() for name in
                             ("webui.py", "studio_session.py", "studio-session.js"))).hexdigest()[:20]


def browser_head(version):
    script = (ROOT / "studio-session.js").read_text(encoding="utf-8")
    return "<script>" + script.replace("__STUDIO_REVISION__", json.dumps(version)) + "</script>"


class UIVersionMiddleware:
    def __init__(self, app, version):
        self.app = app
        self.version = version

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        if scope["method"] == "GET" and path == "/studio/version":
            return await JSONResponse({"version": self.version}, headers={"Cache-Control": "no-store"})(scope, receive, send)
        headers = {key.decode().lower(): value.decode() for key, value in scope.get("headers", [])}
        dispatch = path.startswith(("/gradio_api/run/", "/gradio_api/api/", "/gradio_api/call/")) or path == "/gradio_api/queue/join"
        browser = "origin" in headers or "sec-fetch-mode" in headers
        if scope["method"] == "POST" and dispatch and browser and headers.get(HEADER) != self.version:
            return await JSONResponse({"error": STALE_NOTICE, "code": "STALE_STUDIO_UI"}, status_code=409,
                                      headers={"Cache-Control": "no-store"})(scope, receive, send)

        async def send_uncached(message):
            if message["type"] == "http.response.start" and path in ("/", "/config"):
                message["headers"] = [(key, value) for key, value in message.get("headers", [])
                                      if key.lower() != b"cache-control"] + [(b"cache-control", b"no-store")]
            await send(message)
        return await self.app(scope, receive, send_uncached)
