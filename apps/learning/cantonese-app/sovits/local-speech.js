"use strict";

window.YueLocalSpeech = (() => {
  const endpoint = "http://127.0.0.1:9881";
  if (location.protocol !== "file:" && location.origin !== endpoint) return null;
  const hash = new URLSearchParams(location.hash.slice(1));
  const supplied = hash.get("sovits");
  let token = supplied;
  try {
    if (supplied) {
      sessionStorage.setItem("yue-sovits-session", supplied);
      const cleanUrl = new URL(location.href);
      cleanUrl.hash = "";
      history.replaceState(null, "", cleanUrl.href);
    } else {
      token = sessionStorage.getItem("yue-sovits-session");
    }
  } catch {
    // The launcher fragment can also be used when browser storage is disabled.
  }
  if (!/^[A-Za-z0-9_-]{43}$/.test(token || "")) return null;

  async function request(path, body, signal) {
    const headers = {Authorization: "Bearer " + token};
    if (body) headers["Content-Type"] = "application/json";
    let response;
    try {
      response = await fetch(endpoint + "/api/" + path, {
        method: body ? "POST" : "GET", headers, signal,
        body: body ? JSON.stringify(body) : undefined,
        credentials: "omit",
      });
    } catch (error) {
      if (error.name === "AbortError") throw error;
      throw new Error("本机语音服务连接不上，请重新运行启动脚本。");
    }
    if (!response.ok) {
      const detail = await response.json().catch(() => ({}));
      throw new Error(detail.error || "本机语音请求失败。");
    }
    return response;
  }

  function makeWave(chunks, length) {
    const header = new DataView(new ArrayBuffer(44));
    header.setUint32(0, 0x52494646); // RIFF
    header.setUint32(4, length + 36, true);
    header.setUint32(8, 0x57415645); // WAVE
    header.setUint32(12, 0x666d7420); // fmt
    header.setUint32(16, 16, true);
    header.setUint16(20, 1, true);
    header.setUint16(22, 1, true);
    header.setUint32(24, 32000, true);
    header.setUint32(28, 64000, true);
    header.setUint16(32, 2, true);
    header.setUint16(34, 16, true);
    header.setUint32(36, 0x64617461); // data
    header.setUint32(40, length, true);
    return new Blob([header.buffer, ...chunks], {type: "audio/wav"});
  }

  async function speech(text, voice, speed, signal, onChunk) {
    const response = await request("speech", {text, voice, speed, stream: true}, signal);
    if (!response.headers.get("Content-Type")?.startsWith("application/x-ndjson")) {
      return {wav: await response.blob(), streamed: false};
    }
    const chunks = [];
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let pending = "";
    let length = 0;
    try {
      while (true) {
        const {value, done} = await reader.read();
        if (done) break;
        pending += value;
        let newline;
        while ((newline = pending.indexOf("\n")) >= 0) {
          const frame = JSON.parse(pending.slice(0, newline));
          pending = pending.slice(newline + 1);
          if (frame.error) throw new Error(frame.error);
          if (frame.done && length) return {wav: makeWave(chunks, length), streamed: true};
          if (typeof frame.pcm !== "string") throw new Error("本机音频格式有误。");
          const bytes = Uint8Array.from(atob(frame.pcm), byte => byte.charCodeAt(0));
          if (bytes.length % 2) throw new Error("本机音频片段不完整。");
          chunks.push(bytes);
          length += bytes.length;
          const view = new DataView(bytes.buffer);
          const samples = Float32Array.from({length: bytes.length / 2}, (_, index) => view.getInt16(index * 2, true) / 32768);
          onChunk(samples);
        }
      }
      throw new Error("本机音频传输中断，请重试。");
    } finally {
      await reader.cancel().catch(() => {});
      reader.releaseLock();
    }
  }

  return {
    health: async () => (await request("health")).json(),
    speech,
    async reference(file, text, voice) {
      if (!file || file.size > 8 * 1024 * 1024) throw new Error("请选择小于 8 MB 的参考录音。");
      const bytes = new Uint8Array(await file.arrayBuffer());
      let binary = "";
      for (let offset = 0; offset < bytes.length; offset += 8192) {
        binary += String.fromCharCode(...bytes.subarray(offset, offset + 8192));
      }
      return (await request("reference", {audio: btoa(binary), text, voice})).json();
    },
  };
})();
