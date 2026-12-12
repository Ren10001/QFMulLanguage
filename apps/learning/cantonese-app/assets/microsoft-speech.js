"use strict";

// Native on Android, authenticated loopback companion on desktop. Course audio stays offline.
window.YueMicrosoftSpeech = (() => {
  const native = window.YueNative;
  const sessionKey = "yue-microsoft-session";
  let token;
  try {
    const url = new URL(location.href);
    const hash = new URLSearchParams(url.hash.slice(1));
    token = hash.get("microsoft") || sessionStorage.getItem(sessionKey);
    if (hash.has("microsoft")) {
      sessionStorage.setItem(sessionKey, token);
      hash.delete("microsoft");
      url.hash = hash.toString();
      history.replaceState(null, "", url.href);
    }
  } catch (_) { /* The launcher fragment remains usable without storage. */ }
  let nextId = 0;
  const requests = new Map();
  window.yueMicrosoftResult = (id, success, message, cached) => {
    const request = requests.get(id);
    if (!request) return;
    if (success) request.resolve({cached, native: true});
    else request.reject(new Error(message || "Microsoft 在线合成失败。"));
  };
  async function speech(text, voice, speed, signal) {
    if (signal.aborted) throw new DOMException("已取消", "AbortError");
    if (native && typeof native.speakMicrosoft === "function") {
      return new Promise((resolve, reject) => {
        const id = ++nextId;
        const abort = () => {
          native.cancelMicrosoft();
          finish(reject, new DOMException("已取消", "AbortError"));
        };
        const timer = setTimeout(() => {
          native.cancelMicrosoft();
          finish(reject, new Error("Microsoft 合成超时，请检查网络后重试。"));
        }, 85000);
        function finish(callback, value) {
          clearTimeout(timer);
          signal.removeEventListener("abort", abort);
          requests.delete(id);
          callback(value);
        }
        requests.set(id, {resolve: value => finish(resolve, value), reject: error => finish(reject, error)});
        signal.addEventListener("abort", abort, {once: true});
        try { native.speakMicrosoft(id, text, voice, speed); }
        catch (error) { finish(reject, error); }
      });
    }
    if (!/^[A-Za-z0-9_-]{43}$/.test(token || "")) {
      throw new Error("请双击「启动微软在线合成.cmd」，在打开的学习页面使用此功能。");
    }
    let response;
    try {
      response = await fetch("http://127.0.0.1:8875/api/speech", {
        method: "POST", headers: {"Content-Type": "application/json", Authorization: "Bearer " + token},
        credentials: "omit", signal, body: JSON.stringify({text, voice, speed}),
      });
    } catch (error) {
      if (error.name === "AbortError") throw error;
      throw new Error("连接不上 Microsoft 合成启动器，请重新运行「启动微软在线合成.cmd」。");
    }
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data.error || "Microsoft 在线合成失败，请检查网络后重试。");
    }
    return {blob: await response.blob(), native: false, cached: response.headers.get("X-Yue-Cache") === "hit"};
  }
  return {speech};
})();
