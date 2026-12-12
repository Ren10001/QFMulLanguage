"use strict";

let nextVideoSession = 0;

function hasNativeSongVideo() {
  return typeof native?.openSongVideo === "function";
}

function videoSongView(song) {
  const timingNote = "时间点按视频字幕对齐，点行可跳转。";
  const android = hasNativeSongVideo();
  return `<main class="video-song" style="--song-aspect: ${song.aspect}">
    <div class="video-song-wrap">
      <header>
        <div class="flow-head">${closeButton()}<span class="eyebrow">粤语歌曲 / 港乐经典</span></div>
        <h1 tabindex="-1" lang="yue-HK">${song.title}</h1>
        <p class="video-song-meta">${song.artist} · 时长 ${song.duration} · 粤语</p>
        ${android ? `<div class="video-song-tools video-song-playback" role="group" aria-label="播放选项">
          ${typeof native?.pickSongVideo === "function"
            ? '<button type="button" data-lyrics="pick-video">选择手机里的 MP4</button>' : ""}
          ${typeof native?.openSongInPhonePlayer === "function"
            ? '<button type="button" data-lyrics="phone-player">用手机播放器打开</button>' : ""}
          <button type="button" data-lyrics="compatibility">兼容播放</button>
        </div>` : ""}
        <p class="video-song-error" role="status" hidden></p>
        <div class="video-song-tools" role="group" aria-label="歌词显示">
          <button type="button" data-lyrics="overlay" ${android ? "hidden" : ""}>歌词在下方</button>
          <button type="button" data-lyrics="auto">自动换行</button>
          <button type="button" data-lyrics="chars">整行拼音</button>
          <button type="button" data-lyrics="alternate">显示异读</button>
          <button type="button" data-lyrics="ping">隐藏拼音</button>
          <button type="button" data-lyrics="copy">复制歌词</button>
        </div>
      </header>
      <section class="video-song-stage" aria-label="视频播放器" ${android ? "hidden" : ""}>
        <video controls preload="metadata" playsinline aria-label="${song.artist}《${song.title}》"></video>
        <section class="video-song-overlay" aria-label="视频歌词" hidden>
          <div class="video-song-overlay-head"><span>歌词 · 粤拼</span>
            <button type="button" data-lyrics="hide" aria-label="收起歌词">×</button>
          </div>
          <div class="video-song-overlay-list"></div>
          <p>${timingNote}</p>
        </section>
        <button type="button" class="video-song-show" data-lyrics="show" hidden>显示歌词</button>
      </section>
      <section class="video-song-below" aria-label="歌词">
        <div class="video-song-below-head"><h2>歌词 · 粤拼对照</h2><span></span></div>
        <div class="video-song-list"></div>
      </section>
      <div class="video-song-legend">
        <strong>粤拼说明</strong>
        <p>音节末尾的数字 1–6 表示声调。打开「显示异读」可查看参考稿里标注的其他读音。</p>
        <p>${timingNote}</p>
      </div>
    </div>
  </main>`;
}

function mountVideoSong(root, song) {
  const video = root.querySelector("video");
  const stage = root.querySelector(".video-song-stage");
  const overlayPanel = root.querySelector(".video-song-overlay");
  const overlayList = root.querySelector(".video-song-overlay-list");
  const below = root.querySelector(".video-song-below");
  const list = root.querySelector(".video-song-list");
  const note = root.querySelector(".video-song-below-head span");
  const error = root.querySelector(".video-song-error");
  const buttons = {};
  for (const button of root.querySelectorAll("[data-lyrics]")) buttons[button.dataset.lyrics] = button;
  const android = hasNativeSongVideo();
  let nativeMode = android;
  const wide = !android && window.matchMedia("(min-width: 620px)").matches;
  const state = {overlay: wide, collapsed: false, auto: true, chars: wide, alternate: false, ping: true};
  let times = [];
  let active = -1;
  let nativePosition = 0;
  let chosenVideo = false;
  let compatibilityLoad = 0;
  let restorePosition = 0;
  let nativeError = "";
  let compatibilityLoading = false;
  const session = android ? ++nextVideoSession : 0;

  function formatTime(seconds) {
    const minutes = String(Math.floor(seconds / 60)).padStart(2, "0");
    const remainder = seconds % 60;
    const shown = remainder.toFixed(Number.isInteger(seconds) ? 0 : 1);
    return `${minutes}:${remainder < 10 ? "0" : ""}${shown}`;
  }

  function phonetics(reading) {
    const [main, ...alternates] = reading.split("/");
    const alt = alternates.join("/");
    return `${escapeHtml(main)}${state.alternate && alt ? `<span class="video-song-alt">/${escapeHtml(alt)}</span>` : ""}`;
  }

  function lyricLine(line, index, inOverlay) {
    let content;
    if (state.chars && !inOverlay) {
      let syllable = 0;
      content = `<span class="video-song-chars">${Array.from(line.zh, char => {
        if (char === " ") return '<span class="video-song-space" aria-hidden="true"></span>';
        const reading = line.py[syllable++];
        return `<span class="video-song-char">
          ${state.ping ? `<span class="video-song-ping">${phonetics(reading)}</span>` : ""}
          <span class="video-song-hz">${escapeHtml(char)}</span>
        </span>`;
      }).join("")}</span>`;
    } else {
      const zh = `<span class="video-song-hz">${escapeHtml(line.zh)}</span>`;
      const ping = state.ping ? `<span class="video-song-ping">${line.py.map(phonetics).join(" ")}</span>` : "";
      content = inOverlay ? zh + ping : ping + zh;
    }
    const seekable = index < times.length;
    const time = times.length
      ? `<span class="video-song-time">${seekable ? formatTime(times[index]) : "超出片段"}</span>`
      : "";
    return `<button class="video-song-line${index === active ? " active" : ""}" type="button"
      lang="yue-HK" data-line="${index}" ${index === active ? 'aria-current="true"' : ""} ${seekable ? "" : "disabled"}>
      <span class="video-song-reading">${content}</span>${time}
    </button>`;
  }

  function keepOverlayLineVisible() {
    if (overlayPanel.hidden) return;
    const current = overlayList.querySelector(".active");
    if (!current) return;
    const row = current.getBoundingClientRect();
    const panel = overlayList.getBoundingClientRect();
    if (row.top < panel.top) overlayList.scrollTop += row.top - panel.top - 4;
    else if (row.bottom > panel.bottom) overlayList.scrollTop += row.bottom - panel.bottom + 4;
  }

  function drawLyrics() {
    list.innerHTML = song.lines.map((line, index) => lyricLine(line, index, false)).join("");
    overlayList.innerHTML = song.lines.map((line, index) => lyricLine(line, index, true)).join("");
    note.textContent = !state.ping ? "仅中文" : state.chars ? "每字上方为该字粤拼" : "上行粤拼 · 下行中文";
    keepOverlayLineVisible();
  }

  function applyDisplay() {
    overlayPanel.hidden = !state.overlay || state.collapsed;
    buttons.show.hidden = !state.overlay || !state.collapsed;
    below.hidden = state.overlay;
    buttons.alternate.disabled = !state.ping;
    buttons.overlay.textContent = state.overlay ? "歌词在视频上" : "歌词在下方";
    buttons.auto.textContent = state.auto ? "自动换行" : "手动换行";
    buttons.chars.textContent = state.chars || state.overlay ? "逐字对照" : "整行拼音";
    buttons.ping.textContent = state.ping ? "隐藏拼音" : "显示拼音";
    for (const name of ["overlay", "auto", "alternate", "ping"]) {
      buttons[name].setAttribute("aria-pressed", String(state[name]));
    }
    buttons.chars.setAttribute("aria-pressed", String(!state.overlay && state.chars));
    keepOverlayLineVisible();
  }

  function highlight(position) {
    const index = times.reduce((current, time, i) => time <= position ? i : current, -1);
    if (index === active) return;
    active = index;
    for (const row of root.querySelectorAll("[data-line]")) {
      const selected = Number(row.dataset.line) === index;
      row.classList.toggle("active", selected);
      if (selected) row.setAttribute("aria-current", "true");
      else row.removeAttribute("aria-current");
    }
    keepOverlayLineVisible();
  }

  function setDuration(duration) {
    if (!Number.isFinite(duration) || duration <= 0) return;
    times = song.cues.filter(time => time < duration);
    drawLyrics();
  }

  function showStatus(message) {
    error.textContent = message;
    error.hidden = false;
  }

  video.addEventListener("loadedmetadata", () => {
    setDuration(video.duration);
    if (restorePosition > 0 && restorePosition < video.duration) video.currentTime = restorePosition;
  });
  video.addEventListener("playing", () => { error.hidden = true; });
  video.addEventListener("error", () => {
    const code = video.error?.code;
    if (android) {
      if (!video.hasAttribute("src") || nativeMode) return;
      hideFailedVideo();
      showStatus(`兼容视频播放失败（${nativeError}，播放器错误 ${code || "未知"}）。请选择手机里对应的 MP4。`);
    } else {
      showStatus("暂时无法播放这段视频。");
    }
  });
  video.addEventListener("timeupdate", () => { if (state.auto && !video.seeking) highlight(video.currentTime); });
  video.addEventListener("seeked", () => highlight(video.currentTime));

  function seekToLine(event) {
    const row = event.target.closest("[data-line]");
    if (!row || row.disabled) return;
    const time = times[Number(row.dataset.line)];
    if (nativeMode) {
      native.seekSongVideo(session, Math.round(time * 1000));
    } else {
      video.currentTime = time;
      video.play().catch(problem => {
        if (problem.name !== "AbortError" && !video.error) {
          showStatus("点视频下方的播放按钮继续。");
        }
      });
    }
  }

  overlayList.addEventListener("click", seekToLine);
  list.addEventListener("click", seekToLine);
  buttons.overlay.addEventListener("click", () => {
    state.overlay = !state.overlay;
    state.collapsed = false;
    applyDisplay();
  });
  buttons.auto.addEventListener("click", () => {
    state.auto = !state.auto;
    applyDisplay();
    if (state.auto) highlight(nativeMode ? nativePosition : video.currentTime);
  });
  buttons.chars.addEventListener("click", () => {
    state.chars = state.overlay || !state.chars;
    state.overlay = false;
    applyDisplay();
    drawLyrics();
  });
  for (const name of ["alternate", "ping"]) {
    buttons[name].addEventListener("click", () => {
      state[name] = !state[name];
      applyDisplay();
      drawLyrics();
    });
  }
  buttons.hide.addEventListener("click", () => {
    state.collapsed = true;
    applyDisplay();
    buttons.show.focus({preventScroll: true});
  });
  buttons.show.addEventListener("click", () => {
    state.collapsed = false;
    applyDisplay();
    buttons.hide.focus({preventScroll: true});
  });
  buttons.copy.addEventListener("click", async () => {
    const lyrics = song.lines.map(line => {
      const readings = line.py.map(reading => state.alternate ? reading : reading.split("/")[0]).join(" ");
      return state.ping ? readings + "\n" + line.zh : line.zh;
    });
    const text = [`${song.title} — ${song.artist}`, ...lyrics].join("\n\n");
    let copied = false;
    try {
      if (navigator.clipboard) {
        await navigator.clipboard.writeText(text);
        copied = true;
      }
    } catch (error) {
      // Local files and older WebViews may only support the copy command.
    }
    if (!copied && root.isConnected) {
      const field = document.createElement("textarea");
      field.value = text;
      field.setAttribute("readonly", "");
      field.style.cssText = "position:fixed;left:-9999px";
      root.appendChild(field);
      field.select();
      try {
        copied = document.execCommand("copy");
      } catch (error) {
        copied = false;
      } finally {
        field.remove();
        buttons.copy.focus({preventScroll: true});
      }
    }
    if (root.isConnected) notify(copied ? "已复制歌词。" : "暂时无法复制歌词。");
  });

  drawLyrics();
  applyDisplay();
  let localUrl;
  let closed = false;
  function decodeVideoChunk(encoded) {
    const data = atob(encoded);
    const bytes = new Uint8Array(data.length);
    for (let i = 0; i < data.length; i++) bytes[i] = data.charCodeAt(i);
    return bytes;
  }

  function unloadVideo() {
    video.pause();
    video.removeAttribute("src");
    video.load();
    if (localUrl) {
      URL.revokeObjectURL(localUrl);
      localUrl = null;
    }
  }

  function hideFailedVideo() {
    stage.hidden = true;
    buttons.overlay.hidden = true;
    buttons.compatibility.hidden = false;
    root.classList.add("video-song-needs-file");
    state.overlay = false;
    times = [];
    active = -1;
    unloadVideo();
    applyDisplay();
    drawLyrics();
  }

  if (android) {
    const phonePlayer = buttons["phone-player"];
    const pickVideo = buttons["pick-video"];
    if (pickVideo) {
      pickVideo.addEventListener("click", () => {
        video.pause();
        pickVideo.disabled = true;
        native.pickSongVideo(session, song.video);
      });
      window.yueSongPickerResult = (id, selected, message) => {
        if (id !== session) return;
        pickVideo.disabled = false;
        if (!selected) {
          if (message) showStatus(message);
          return;
        }
        compatibilityLoad++;
        compatibilityLoading = false;
        chosenVideo = true;
        nativeMode = true;
        nativePosition = 0;
        times = [];
        active = -1;
        state.overlay = false;
        applyDisplay();
        drawLyrics();
        stage.hidden = true;
        buttons.overlay.hidden = true;
        buttons.compatibility.hidden = false;
        unloadVideo();
        root.classList.remove("video-song-needs-file");
        showStatus("正在读取所选视频…");
      };
    }
    if (phonePlayer) {
      phonePlayer.addEventListener("click", () => {
        video.pause();
        phonePlayer.disabled = true;
        phonePlayer.textContent = "正在打开…";
        native.openSongInPhonePlayer(session, song.video);
      });
      window.yuePhonePlayerResult = (id, message) => {
        if (id !== session) return;
        phonePlayer.disabled = false;
        phonePlayer.textContent = "用手机播放器打开";
        if (message) showStatus(message);
      };
      document.addEventListener("visibilitychange", resetPhonePlayer);
    }

    function resetPhonePlayer() {
      if (!document.hidden && phonePlayer.disabled) window.yuePhonePlayerResult(session, "");
    }

    async function useCompatibilityVideo(positionMs, detail) {
      const attempt = ++compatibilityLoad;
      compatibilityLoading = true;
      nativeMode = false;
      native.closeSongVideo(session);
      nativeError = detail || "系统播放器失败";
      restorePosition = positionMs / 1000;
      times = [];
      active = -1;
      drawLyrics();
      buttons.compatibility.hidden = true;
      showStatus("正在读取离线兼容视频…");
      try {
        const chunks = [];
        let offset = 0;
        while (!closed && attempt === compatibilityLoad) {
          const encoded = native.readSongVideo(song.video, offset);
          if (encoded === null) throw new Error("Could not read compatibility video");
          if (!encoded) break;
          const bytes = decodeVideoChunk(encoded);
          chunks.push(bytes);
          offset += bytes.length;
          if (chunks.length % 4 === 0) await new Promise(resolve => setTimeout(resolve, 0));
        }
        if (closed || attempt !== compatibilityLoad) return;
        if (!offset) throw new Error("Empty compatibility video");
        localUrl = URL.createObjectURL(new Blob(chunks, {type: "video/webm"}));
        stage.hidden = false;
        buttons.overlay.hidden = false;
        root.classList.remove("video-song-needs-file");
        video.src = localUrl;
        showStatus("已切换到离线兼容视频，请点播放。");
      } catch (problem) {
        if (!closed && attempt === compatibilityLoad) {
          hideFailedVideo();
          showStatus(`包内视频读取失败（${nativeError}）。请选择手机里对应的 MP4。`);
        }
      } finally {
        if (attempt === compatibilityLoad) compatibilityLoading = false;
      }
    }

    window.yueSongVideoUpdate = (id, durationMs, positionMs, event, detail) => {
      if (id !== session || !nativeMode) return;
      if (event === "error") {
        if (chosenVideo) {
          times = [];
          active = -1;
          drawLyrics();
          root.classList.add("video-song-needs-file");
          showStatus(`所选视频无法在 App 内播放（${detail || "系统播放器失败"}）。可重新选择文件或试用兼容播放。`);
          return;
        }
        useCompatibilityVideo(positionMs, detail);
        return;
      }
      if (event === "ready") {
        error.hidden = true;
        setDuration(durationMs / 1000);
      }
      nativePosition = positionMs / 1000;
      if (state.auto || event === "seek") highlight(nativePosition);
    };
    buttons.compatibility.addEventListener("click", () => {
      if (nativeMode) useCompatibilityVideo(nativePosition * 1000, "手动切换");
      else if (!compatibilityLoading && !localUrl) useCompatibilityVideo(restorePosition * 1000, nativeError);
    });
    if (!native.openSongVideo(session, song.video)) useCompatibilityVideo(0, "系统播放器未启动");
    return () => {
      closed = true;
      window.yueSongVideoUpdate = null;
      window.yueSongPickerResult = null;
      if (phonePlayer) {
        document.removeEventListener("visibilitychange", resetPhonePlayer);
        window.yuePhonePlayerResult = null;
        native.cancelPhonePlayer(session);
      }
      if (nativeMode) native.closeSongVideo(session);
      else unloadVideo();
    };
  }

  const embedded = document.getElementById(`desktop-video-${song.video}`);
  if (embedded) {
    const bytes = decodeVideoChunk(embedded.textContent.trim());
    localUrl = URL.createObjectURL(new Blob([bytes], {type: "video/mp4"}));
  }
  video.src = localUrl || `song-media/${song.video}.mp4`;
  return unloadVideo;
}
