(() => {
  "use strict";
  const revision = __STUDIO_REVISION__;
  const draftKey = "musiclib-manuscript-v1";
  const originalFetch = window.fetch.bind(window);
  let stale = false;
  let checking;
  function saveDraft() {
    const field = document.querySelector("#script textarea");
    if (!field) return false;
    try { localStorage.setItem(draftKey, JSON.stringify({text: field.value})); return true; }
    catch (_) { return false; }
  }
  function showUpdate() {
    stale = true;
    if (document.getElementById("studio-update-notice")) return;
    const banner = document.createElement("div");
    banner.id = "studio-update-notice";
    banner.setAttribute("role", "alert");
    banner.style.cssText = "position:fixed;top:12px;left:12px;right:12px;z-index:10000;padding:16px;background:#fff3cd;color:#332500;border:1px solid #c3a349;border-radius:12px;font:16px/1.6 sans-serif;box-shadow:0 4px 20px #0004";
    const note = document.createElement("span");
    note.textContent = saveDraft() ? "工作台已更新，文稿已暂存在本机。请刷新页面后继续。 "
                                 : "工作台已更新，请先复制文稿，再刷新页面继续。 ";
    const button = document.createElement("button");
    button.textContent = "刷新并恢复文稿";
    button.type = "button";
    button.style.cssText = "padding:8px 16px;margin-left:12px;border:0;border-radius:8px;background:#175d45;color:white;cursor:pointer";
    button.addEventListener("click", () => { saveDraft(); location.reload(); });
    banner.append(note, button);
    document.body.append(banner);
  }
  window.fetch = async function(input, init) {
    const url = new URL(typeof input === "string" || input instanceof URL ? input : input.url, location.href);
    const dispatch = url.origin === location.origin && (/^\/gradio_api\/(run|api|call)\//.test(url.pathname) || url.pathname === "/gradio_api/queue/join");
    if (dispatch) {
      const headers = new Headers(input instanceof Request ? input.headers : undefined);
      new Headers(init?.headers).forEach((value,key) => headers.set(key,value));
      headers.set("X-MusicLib-UI-Version", revision);
      init = {...init, headers};
      saveDraft();
    }
    const response = await originalFetch(input, init);
    if (dispatch && response.status === 409) {
      const data = await response.clone().json().catch(() => ({}));
      if (data.code === "STALE_STUDIO_UI") showUpdate();
    }
    return response;
  };
  document.addEventListener("input", event => {
    if (event.target.matches?.("#script textarea")) saveDraft();
  });
  document.addEventListener("click", event => {
    if (stale && event.target.closest("button") && !event.target.closest("#studio-update-notice")) {
      event.preventDefault(); event.stopImmediatePropagation(); showUpdate();
    }
  }, true);
  let restored = false;
  function restoreDraft() {
    if (restored) return;
    const field = document.querySelector("#script textarea");
    if (!field) return;
    restored = true;
    try {
      const saved = JSON.parse(localStorage.getItem(draftKey));
      if (typeof saved?.text === "string" && saved.text.length <= 20000) {
        field.value = saved.text;
        field.dispatchEvent(new Event("input", {bubbles: true}));
      }
    } catch (_) { /* Browser storage may be unavailable. */ }
  }
  // Gradio invokes this after its controls have mounted and bound their values.
  // Restoring against the initial HTML can change only the visible textarea,
  // leaving the submitted component value at the default manuscript.
  window.musiclibRestoreDraft = restoreDraft;
  async function checkVersion() {
    if (checking || document.hidden) return;
    checking = originalFetch("/studio/version", {cache:"no-store"})
      .then(response => response.ok ? response.json() : null)
      .then(data => { if (data?.version && data.version !== revision) showUpdate(); })
      .catch(() => {}).finally(() => { checking = null; });
    await checking;
  }
  function ready() {
    checkVersion();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready, {once:true});
  else ready();
  document.addEventListener("visibilitychange", checkVersion);
  window.addEventListener("pagehide", saveDraft);
  setInterval(checkVersion, 10000);
})();
