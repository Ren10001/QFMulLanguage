"use strict";

const app = document.getElementById("app");
const overlay = document.getElementById("overlay");
const toast = document.getElementById("toast");
const native = window.YueNative;
const audioPlayer = native || window.YueDesktopAudio || assetAudio;
const localSpeech = native ? null : window.YueLocalSpeech;
const microsoftSpeech = window.YueMicrosoftSpeech;
const localGenerating = "正在本机生成粤语语音…";
const localStreaming = "正在播放，后续片段继续生成。";
const storageKey = "yuechuang-progress-v1";
const dailyGoal = 20;
const roundLimit = 8;
const difficulties = {
  easy: {label: "轻松", score: 60, hearts: null, options: 3},
  standard: {label: "标准", score: 75, hearts: 3, options: 4},
  hard: {label: "挑战", score: 85, hearts: 2, options: 4}
};
const voices = {male: "男声（离线）", female: "女声（离线）", msMale: "男声 3 · WanLung", msFemale: "女声 4 · HiuMaan"};
const voiceProfiles = {
  female: "轻柔清晰女声 · 离线", male: "沉稳清晰男声 · 离线",
  msMale: "Microsoft WanLung 男声 · 离线", msFemale: "Microsoft HiuMaan 女声 · 离线"
};
const voiceComparison = cardsById.get("2-2-1");
const voiceChecks = [
  {label: "六个声调", ...toneSequence},
  {label: "三个入声韵尾 -p / -t / -k", ...enteringSequence},
  {label: "词组读音", ...cardsById.get("2-3-4")},
  {label: "口语语气词", ...cardsById.get("3-3-1")},
  {label: "口语变调", ...cardsById.get("1-5-1")}
];
const speechRates = {slow: "0.75×", normal: "1×", fast: "1.25×"};
const routeLessons = lessons.filter(item => !item.free);
const availableSongs = [...songs, qianqianSong, lostSong];
let page = "route";
let screen = "home";
let selectedStage = 0;
let lesson = null;
let activeSong = null;
let unmountVideoSong;
let languageMode = "annotate";
let languageInput = "";
let languageResult = null;
let localSpeechJob;
let microsoftSpeechJob;
let localDownload;
let localDownloadName = "粤语朗读.wav";
let playingClip;
let playingFallback;
let voiceLibraryReturn;
const languageModes = {
  annotate: {label: "粤拼标注", example: "聽日見！你今晚得唔得閒？"},
  toYue: {label: "普通话 → 粤语", example: "你好，明天我想去买东西。"},
  toMandarin: {label: "粤语 → 普通话", example: "你喺邊度？我仲未食飯。"}
};
let round = null;
let result = null;
let toastTimer;
let dialogFocus;
let forceReading = false;

function readProgress() {
  try {
    const stored = JSON.parse(native ? native.readProgress() : localStorage.getItem(storageKey));
    if (stored?.version === 1 && stored.passed && stored.days && stored.mistakes) {
      const startStage = Number.isInteger(stored.startStage) && stages[stored.startStage] ? stored.startStage : 0;
      const difficulty = Object.keys(difficulties).includes(stored.difficulty) ? stored.difficulty : "standard";
      let voice = Object.keys(voices).includes(stored.voice) ? stored.voice : "male";
      if (isMicrosoftVoice(voice) && !microsoftVoiceAvailable(voice)) voice = microsoftVoices[voice].fallback;
      const speechRate = Object.keys(speechRates).includes(stored.speechRate) ? stored.speechRate : "normal";
      const speechEngine = ["sovits", "microsoft"].includes(stored.speechEngine) ? stored.speechEngine : "builtin";
      const {azure: obsoleteAzureSettings, ...saved} = stored;
      return {...saved, startStage, difficulty, voice, speechRate, speechEngine};
    }
  } catch (error) {
    console.warn("Could not load progress", error);
  }
  return {version: 1, passed: {}, days: {}, mistakes: {}, startStage: 0, difficulty: "standard", voice: "male", speechRate: "normal", speechEngine: "builtin"};
}

const progress = readProgress();
const keepExistingRoute = !!progress.passed["1-1"] && !jyutpingLessons.some(item => progress.passed[item.id]);
selectedStage = nextLesson()?.stageIndex ?? progress.startStage;

function saveProgress() {
  try {
    const value = JSON.stringify(progress);
    if (native) {
      if (!native.saveProgress(value)) throw new Error("Preferences write failed");
    } else {
      localStorage.setItem(storageKey, value);
    }
  } catch (error) {
    notify("暂时无法保存进度，本次学习记录只会保留在当前会话。");
  }
}

function localDay(offset = 0) {
  const date = new Date();
  date.setDate(date.getDate() + offset);
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map(part => String(part).padStart(2, "0")).join("-");
}

function streak() {
  let offset = progress.days[localDay()] ? 0 : -1;
  let count = 0;
  while (progress.days[localDay(offset)]) {
    count++;
    offset--;
  }
  return count;
}

function nextLesson() {
  return routeLessons.find(item => item.stageIndex >= progress.startStage && !progress.passed[item.id]
    && (!item.sections || !keepExistingRoute));
}

function isFreePractice(item) {
  return page === "free" || item.free;
}

function mistakeCards() {
  return Object.keys(progress.mistakes)
    .sort((a, b) => progress.mistakes[b].time - progress.mistakes[a].time)
    .map(id => cardsById.get(id))
    .filter(Boolean);
}

function notify(message, duration = 3600) {
  clearTimeout(toastTimer);
  toast.textContent = message;
  toast.hidden = false;
  if (duration) toastTimer = setTimeout(() => { toast.hidden = true; }, duration);
}

function icon(name) {
  return `<svg class="icon" aria-hidden="true"><use href="#i-${name}"></use></svg>`;
}

function mascot() {
  return '<svg class="mascot" viewBox="0 0 246 190" aria-hidden="true"><use href="#i-yuzu"></use></svg>';
}

function action(label, handler, value = "", className = "primary", disabled = false) {
  return `<button type="button" class="${className}" data-action="${handler}" data-value="${value}" ${disabled ? "disabled" : ""}>${label}</button>`;
}

function bar(value, label) {
  const percent = Math.max(0, Math.min(100, value));
  return `<div class="bar" role="progressbar" aria-label="${label}" aria-valuenow="${Math.round(percent)}" aria-valuemin="0" aria-valuemax="100"><span style="width:${percent}%"></span></div>`;
}

function audioButton(card, label = "播放粤语", command = "audio") {
  return `<button type="button" class="icon-btn audio" data-action="${command}" data-value="${card.id}" aria-label="${label}" title="${label}">${icon("audio")}</button>`;
}

function phrase(card) {
  return `<span lang="yue-HK">${card.text}</span>`;
}

function escapeHtml(text) {
  const entities = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"};
  return text.replace(/[&<>"']/g, character => entities[character]);
}

function rubyText(annotation) {
  return annotation.map(({character, reading, unknown}) => {
    const label = escapeHtml(character);
    return reading ? `<ruby>${label}<rt>${escapeHtml(reading)}</rt></ruby>`
      : unknown ? `<ruby class="unknown"><span>${label}</span><rt>?</rt></ruby>` : label;
  }).join("");
}

function pageTitle(kicker, title, subtitle) {
  return `<header class="page-title"><p class="eyebrow">${kicker}</p><h1 tabindex="-1">${title}</h1><p>${subtitle}</p></header>`;
}

const brand = '<div class="brand"><span class="brand-mark" aria-hidden="true">粤</span><div><strong><span>吉吉国王</span><wbr><span>学粤语</span></strong><small>CANTONESE</small></div></div>';
const tabs = [["route", "route", "学习路线"], ["free", "star", "自由练习"], ["songs", "music", "粤语歌曲"], ["language", "translate", "标注互译"], ["review", "book", "错题复习"], ["progress", "chart", "我的进度"]];

function metric(kind, value, label) {
  return `<div class="metric"><span class="mini ${kind === "bolt" ? "xp" : ""}">${icon(kind)}</span><div><strong class="number">${value}</strong><small>${label}</small></div></div>`;
}

function home() {
  const xp = Object.values(progress.days).reduce((total, value) => total + value, 0);
  const today = progress.days[localDay()] || 0;
  const days = streak();
  const count = mistakeCards().length;
  const nav = tabs.map(([key, symbol, label]) =>
    `<button type="button" data-action="page" data-value="${key}" ${page === key ? 'aria-current="page"' : ""}>${icon(symbol)}${label}</button>`
  ).join("");
  const views = {route: routeView, free: freeView, songs: songsView, language: languageView, review: reviewView, progress: progressView};
  const content = views[page](xp, days, today);
  return `<div class="layout">
    <div class="mobile-head">${brand}<div class="mobile-metrics">
      <span aria-label="连续学习 ${days} 天">${icon("fire")}${days} 天</span><span aria-label="${xp} 经验值">${icon("bolt")}${xp} XP</span>
    </div></div>
    <aside class="side">${brand}<nav class="nav" aria-label="主导航">${nav}</nav><p class="side-note">每天几分钟，<br>从第一句开始讲粤语。</p></aside>
    <main>${content}</main>
    <aside class="rail" aria-label="学习概览">
      <section class="panel"><h2>学习概览</h2><div class="rail-metrics">${metric("fire", days, "连续天数")}${metric("bolt", xp, "累计 XP")}</div></section>
      <section class="panel"><h2>今日目标</h2>${bar(today / dailyGoal * 100, "今日经验值进度")}<p class="fine">${today} / ${dailyGoal} XP ${today >= dailyGoal ? "· 已达成" : ""}</p></section>
      <section class="panel hint-panel"><h2>一句粤语</h2><p lang="yue-HK"><strong>聽日見</strong></p><p class="ping">ting1 jat6 gin3</p><p class="fine">明天见。下次道别就试试这句。</p></section>
      ${count ? action(`复习 ${count} 道错题 ${icon("arrow")}`, "page", "review", "secondary") : ""}
    </aside>
  </div>`;
}

function difficultyPicker() {
  const options = Object.entries(difficulties).map(([key, mode]) =>
    `<option value="${key}" ${key === progress.difficulty ? "selected" : ""}>${mode.label}</option>`
  ).join("");
  return `<label class="setting"><span>练习难度</span><select data-setting="difficulty">${options}</select></label>`;
}

function difficultyNote({score, hearts}, unrestricted = false) {
  return `答对至少 ${score}% 达标，${hearts === null || unrestricted ? "可答完全部题目" : `${hearts} 颗心用完即结束`}。`;
}

function audioSettings(showEngine = false) {
  const microsoft = isMicrosoftVoice(progress.voice);
  function picker(setting, title, values, unavailable) {
    const selected = progress[setting] === unavailable ? "builtin" : progress[setting];
    const options = Object.entries(values).map(([key, label]) => {
      const microsoftOption = setting === "voice" && isMicrosoftVoice(key);
      const missing = microsoftOption && !microsoftVoiceAvailable(key);
      const toneOnly = microsoftOption && !missing && !microsoftCourseVoiceAvailable(key);
      const coverage = missing ? "（未打包）" : toneOnly ? "（九声六调）" : "";
      return `<option value="${key}" ${selected === key ? "selected" : ""} ${unavailable === key || missing ? "disabled" : ""}>${label}${coverage}</option>`;
    }).join("");
    return `<label class="setting"><span>${title}</span><select data-setting="${setting}">${options}</select></label>`;
  }
  const engines = {builtin: "仅本地音库（离线）", microsoft: "Microsoft 在线合成（新文字）"};
  if (!native) engines.sovits = localSpeech ? "GPT-SoVITS 本机" : "GPT-SoVITS 本机（需启动）";
  const engine = !showEngine ? "" : picker("speechEngine", "新文字朗读方式", engines, localSpeech ? undefined : "sovits");
  const test = typeof native?.testAudio === "function" ? action("声音测试", "test-audio", "", "secondary") : "";
  return `<div class="settings-grid audio-settings">${picker("voice", "朗读音色", voices)}${picker("speechRate", "朗读语速", speechRates)}
    ${engine}${action("声音库", "open-voices", "", "secondary")}${test}</div>`;
}

function speechClipId(id, voice = progress.voice, speed = progress.speechRate) {
  return voice === "male" && speed === "normal" ? id : `${id}-${voice}-${speed}`;
}

function voiceLibraryView() {
  const profiles = Object.entries(voiceProfiles).map(([voice, title]) => {
    const selected = progress.voice === voice;
    const missing = isMicrosoftVoice(voice) && !microsoftVoiceAvailable(voice);
    const toneOnly = isMicrosoftVoice(voice) && !missing && !microsoftCourseVoiceAvailable(voice);
    const note = missing ? "这个版本尚未打包此音色的音频。"
      : toneOnly ? "已收录「认识九声六调」录音。试听「番茄酱牛腩面一百碟」。" : "";
    return `<article class="panel voice-profile${selected ? " selected" : ""}">
      <h2>${title}</h2>${note ? `<p class="fine">${note}</p>` : ""}<div class="song-actions">
        <button type="button" class="secondary" data-action="voice-preview" data-value="${voice}" aria-label="试听${title}" ${missing ? "disabled" : ""}>${icon("audio")} 试听</button>
        <button type="button" class="${selected ? "secondary" : "primary"}" data-action="voice-select" data-value="${voice}" aria-label="使用${title}" aria-pressed="${selected}" ${missing ? "disabled" : ""}>${selected ? "使用中" : "使用"}</button>
      </div>
    </article>`;
  }).join("");
  const checks = voiceChecks.map((sample, index) =>
    `<li><div><p class="fine">${sample.label}</p><strong lang="yue-HK">${sample.text}</strong><p class="ping">${sample.ping}</p></div>
      ${audioButton({id: index}, `试听${sample.label}`, "voice-check")}</li>`
  ).join("");
  return `<main class="flow voice-library">
    <header class="flow-head">${closeButton()}</header>
    <h1 tabindex="-1">粤语声音库</h1>
    <p class="muted">课程优先播放预制的本地录音。新文字可在「标注互译」选择 Microsoft 在线合成；生成后缓存，重复播放可离线使用。</p>
    <p class="voice-example"><span class="fine">对比试听</span> <strong lang="yue-HK">${voiceComparison.text}</strong></p>
    <div class="voice-profiles">${profiles}</div>
    <section class="panel"><h2>Microsoft 在线合成</h2>
      <p class="fine">使用 WanLung 男声或 HiuMaan 女声朗读新文稿，支持三档语速。首次生成需联网，文稿会发送至微软。手机无需电脑开机；电脑请使用「启动微软在线合成.cmd」。已有的发音校对录音优先播放。</p>
      ${action("试用 Microsoft 在线朗读", "voice-online-check", "", "secondary")}</section>
    <section class="panel voice-checks">
      <h2>发音对照</h2>
      <p class="fine">用当前音色试听，对照粤拼检查声调、韵尾和口语读音。</p>
      <ul>${checks}</ul>
      <div class="song-actions">${action("停止播放", "stop-audio", "", "secondary")}
        ${localSpeech && !isMicrosoftVoice(progress.voice) ? action("用本机音色试读", "voice-local-check", "", "secondary") : ""}</div>
    </section>
    ${localSpeech && !isMicrosoftVoice(progress.voice) ? `<section class="panel my-voice">
      <h2>我的声音</h2><p class="fine">用本机 GPT-SoVITS 为当前音色添加 3–10 秒粤语参考录音。</p>
      ${action("设置参考录音", "voice-local-reference", "", "secondary")}
    </section>` : ""}
  </main>`;
}

function learningSettings() {
  const options = stages.map((item, index) =>
    `<option value="${index}" ${index === progress.startStage ? "selected" : ""}>${item.title}</option>`
  ).join("");
  return `<section class="panel preferences" aria-label="学习设置"><div class="settings-grid">
    <label class="setting"><span>起学等级</span><select data-setting="startStage">${options}</select></label>${difficultyPicker()}
    </div><p class="fine">起学等级用于推荐下一课。所有课程都可以直接进入。${difficultyNote(difficulties[progress.difficulty])}</p>
    ${audioSettings()}</section>`;
}

function lessonTitle(item) {
  return item.challenge ? stages[item.stageIndex].title + item.title : item.title;
}

function lessonRow(item, current) {
  const passed = !!progress.passed[item.id];
  const active = item === current;
  return `<li><button type="button" data-action="lesson" data-value="${item.id}" class="lesson-row ${active ? "active" : ""}">
    <span class="lesson-badge">${icon(item.icon)}</span>
    <span class="lesson-copy"><strong>${lessonTitle(item)}</strong><small>${item.subtitle}</small></span>
    ${item.free && page === "route" ? '<span class="free-tag">自由</span>' : ""}
    <span class="lesson-status" aria-label="${passed ? "已通关" : active ? "推荐下一课" : "可开始"}">${icon(passed ? "check" : "chevron")}</span>
  </button></li>`;
}

function freeView() {
  return `${pageTitle("OPEN PRACTICE", "自由练习", "任选一课或阶段挑战，随时学习和复习。每轮都能答完全部题目。")}
    ${stages.map(stage => `<section>
      <div class="section-label"><h2>${stage.title}</h2><span>${stage.name}</span></div>
      <ol class="route-list">${stage.lessons.map(item => lessonRow(item)).join("")}</ol>
    </section>`).join("")}`;
}

function songsView() {
  return `${pageTitle("CANTONESE SONGS", "粤语歌曲", "用练习歌和港乐经典跟唱，查看歌词和粤拼。")}
    <div class="song-list">${availableSongs.map(song => `<section class="stage-banner ${song.theme} song-tile">
      <span class="lesson-badge">${icon("music")}</span>
      <div><span class="eyebrow">${song.level} · ${song.lines.length} 句</span><h2 lang="yue-HK">${song.title}</h2><p>${song.description}</p></div>
      ${action("开始学", "song", song.id, "secondary")}
    </section>`).join("")}</div>`;
}

function songView() {
  if (activeSong.video) return videoSongView(activeSong);
  return `<main class="flow">
    <header class="flow-head">${closeButton()}<span class="eyebrow">粤语歌曲 / ${activeSong.level}</span></header>
    ${pageTitle("LISTEN & SING", activeSong.title, activeSong.description)}
    <section class="panel song-controls">
      <div class="song-actions">
        ${action(`${icon("music")} 听整首`, "song-audio", `${activeSong.id}-full`)}
        ${action("停止播放", "stop-audio", "", "secondary")}
      </div>
      ${audioSettings()}
      <p class="fine">整首和逐句跟唱使用合成演唱。音色和语速用于逐句朗读。</p>
    </section>
    <div class="section-label"><h2>逐句学唱</h2><span>歌词 · 粤拼 · 普通话</span></div>
    <ol class="song-list lyrics">${activeSong.lines.map((line, index) => `<li class="panel lyric-row">
      <span class="choice-key">${index + 1}</span>
      <div class="lyric-copy"><strong class="annotation" lang="yue-HK">${rubyText(cantoneseAnnotation(line.text, line.ping))}</strong><p class="fine">${line.meaning}</p></div>
      <div class="song-actions">
        ${action("跟唱", "song-audio", line.sungId, "secondary")}
        ${action("朗读", "audio", line.id, "secondary")}
      </div>
    </li>`).join("")}</ol>
  </main>`;
}

function languageView() {
  const options = Object.entries(languageModes).map(([key, mode]) =>
    `<option value="${key}" ${languageMode === key ? "selected" : ""}>${mode.label}</option>`
  ).join("");
  return `${pageTitle("JYUTPING & TRANSLATION", "标注与互译", "离线逐字查粤拼，或在普通话与粤语口语之间翻译日常短句。")}
    <form class="panel language-form" id="language-form">
      <label class="setting"><span>处理方式</span><select id="language-mode">${options}</select></label>
      <label for="language-input">输入文字</label>
      <textarea id="language-input" rows="5" maxlength="1200" required placeholder="${languageModes[languageMode].example}">${escapeHtml(languageInput)}</textarea>
      <div class="song-actions">
        <button type="submit" class="primary">${languageMode === "annotate" ? "标注粤拼" : "翻译"}</button>
        ${action("试用示例", "language-example", "", "secondary")}
        ${action(`${icon("audio")} 朗读`, "language-read", "", "secondary")}
      </div>
      ${audioSettings(true)}
      <p class="fine" id="microsoft-status" role="status">${progress.speechEngine === "microsoft"
        ? "Microsoft：本地音库优先；新文字首次联网生成，重复播放读取缓存。文稿会发送至微软，粤拼仅供核对。"
        : "当前使用离线音库；可切换 Microsoft 在线合成来朗读新文字。"}</p>
      ${localSpeech && !isMicrosoftVoice(progress.voice) ? `<details class="local-voice">
        <summary>GPT-SoVITS 本机参考录音</summary>
        <p class="fine">参考录音决定音色。选择上方男声或女声槽位，添加一段 3–10 秒的干净粤语录音和对应文字。使用本人录音或已获授权的声音。</p>
        <label for="local-reference">参考录音</label><input type="file" id="local-reference" accept="audio/*,.wav,.mp3,.m4a">
        <label for="local-transcript">录音对应文字</label><textarea id="local-transcript" rows="2" maxlength="180"></textarea>
        <div class="song-actions">${action("保存到所选音色", "local-reference", "", "secondary")}${action("检查本机服务", "local-health", "", "secondary")}</div>
        <p class="fine" id="local-status" role="status"></p>
      </details>` : !native ? `<p class="fine">要使用 GPT-SoVITS 本机引擎，请双击项目目录中的「启动本机粤语合成.cmd」，等模型就绪后，在启动器打开的标签页里选择该引擎。</p>` : ""}
      <p class="fine">标注保留原字和标点。互译以日常口语词句为主，未匹配部分会标出。</p>
    </form>
    <section class="panel language-result" id="language-result" tabindex="-1" ${languageResult ? "" : "hidden"}>${languageResult ? languageOutput() : ""}</section>`;
}

function languageOutput() {
  const {pieces, annotation} = languageResult;
  const controls = `<div class="song-actions language-playback">
    ${action(`${icon("audio")} ${languageMode === "toYue" ? "朗读粤语译文" : "朗读粤语原文"}`, "language-read", "", "secondary")}
    ${action("停止播放", "stop-audio", "", "secondary")}
    ${!native && (localSpeech || microsoftSpeech) ? `<a class="secondary" id="local-download" download="${localDownloadName}" ${localDownload ? `href="${localDownload}"` : "hidden"}>下载音频</a>` : ""}
  </div>`;
  const output = pieces ? `<h2>${languageMode === "toYue" ? "粤语译文" : "普通话译文"}</h2>
    <p class="language-text" lang="${languageMode === "toYue" ? "yue-HK" : "zh-Hans"}">${pieces.map(({text, uncertain}) =>
      uncertain ? `<mark class="unmatched">${escapeHtml(text)}</mark>` : escapeHtml(text)
    ).join("")}</p>
    ${pieces.some(piece => piece.uncertain) ? '<p class="fine">浅黄色标出词库未匹配的片段，已保留其文字供核对。</p>' : ""}` : "";
  if (!annotation) return output + controls;
  const unknown = annotation.filter(item => item.unknown);
  const alternatives = new Map(annotation.filter(item => item.candidates.length > 1)
    .map(item => [item.character + " " + item.reading, item]));
  return `${output}${controls}<h2>逐字粤拼</h2><p class="language-text annotation" lang="yue-HK">${rubyText(annotation)}</p>
    <p class="ping language-text">${annotation.filter(item => item.reading || item.unknown).map(item => escapeHtml(item.reading || "?")).join(" ")}</p>
    ${unknown.length ? `<p class="fine">有 ${unknown.length} 个汉字未找到读音，以 ? 标出。</p>` : ""}
    ${alternatives.size ? `<details class="reading-details"><summary>查看多音字候选</summary><ul>
      ${[...alternatives.values()].map(({character, reading, candidates}) =>
        `<li><strong>${escapeHtml(character)}</strong> · ${escapeHtml(reading)}（本句）｜${escapeHtml(candidates.filter(value => value !== reading).join(" / "))}</li>`
      ).join("")}</ul></details>` : ""}`;
}

function processLanguage() {
  const text = languageInput.trim();
  if (!text) {
    notify("请先输入要标注或翻译的文字。");
    return;
  }
  stopPlayback();
  const pieces = languageMode === "annotate" ? null : translateOffline(text, languageMode === "toYue");
  const yue = languageMode === "annotate" ? text : languageMode === "toYue" ? pieces.map(piece => piece.text).join("") : null;
  const reading = cantoneseAnnotation(yue ?? text);
  clearLocalDownload();
  languageResult = {pieces, annotation: yue === null ? null : reading, reading, speechText: yue ?? text};
  const panel = document.getElementById("language-result");
  mountControls(panel, languageOutput());
  panel.hidden = false;
  panel.focus({preventScroll: true});
  panel.scrollIntoView({block: "nearest"});
}

function playLanguageReading() {
  const input = document.getElementById("language-input").value;
  if (!languageResult || input !== languageInput) {
    languageInput = input;
    processLanguage();
  }
  if (!languageResult) return;
  if (isMicrosoftVoice(progress.voice)) {
    const card = checkedPhrases.get(readingKey(languageResult.speechText));
    const index = toneMnemonics.indexOf(card);
    const id = index >= 0 ? `tone-mnemonics-${index}` : card?.id;
    const fallback = voice => playOfflineReading(languageResult.reading, voice);
    const clip = id && microsoftClipId(id, progress.voice, progress.speechRate);
    if (microsoftClipIds.has(clip)) playMicrosoftClip(id, progress.voice, fallback);
    else if (progress.speechEngine === "microsoft" && microsoftSpeech) {
      playMicrosoftSpeech(languageResult.speechText, () => fallback(microsoftVoices[progress.voice].fallback));
    } else playMicrosoftClip(id, progress.voice, fallback);
    return;
  }
  const courseClip = progress.voice === "female" && checkedPhrases.get(readingKey(languageResult.speechText));
  if (localSpeech && progress.speechEngine === "sovits" && !courseClip?.tone) {
    playLocalSpeech(languageResult.speechText);
    return;
  }
  if (courseClip) {
    playBundledAudio(speechClipId(courseClip.id));
    return;
  }
  playOfflineReading(languageResult.reading);
}

function playOfflineReading(annotation, voice = progress.voice) {
  stopPlayback();
  const {played, skipped} = readCantonese(annotation, voice, progress.speechRate, error => {
    console.warn("Cantonese text playback failed", error);
    notify("暂时无法播放，请重试。");
  });
  if (!played) notify("这段文字里没有可朗读的粤语读音。");
  else if (skipped) notify("已跳过没有粤语读音的字或外文。");
}

function playMicrosoftClip(id, voice, fallback) {
  const useFallback = () => {
    notify("已使用内置离线音色播放。");
    fallback(microsoftVoices[voice].fallback);
  };
  const clip = id && microsoftClipId(id, voice, progress.speechRate);
  if (microsoftClipIds.has(clip)) playBundledAudio(clip, useFallback);
  else useFallback();
}

function playJyutping(ping, card, voice = progress.voice) {
  if (isMicrosoftVoice(voice)) {
    playMicrosoftClip(microsoftJyutpingId(ping), voice, offlineVoice => playJyutping(ping, card, offlineVoice));
    return;
  }
  stopPlayback();
  const failed = () => {
    const question = screen === "quiz" && round.questions[round.index];
    if (card?.spelling.listening && question?.card === card && !round.feedback) {
      forceReading = true;
      render();
      notify("发音暂时无法播放，请看例字选粤拼。");
    } else {
      notify("发音暂时无法播放，请重试。");
    }
  };
  const annotation = ping.split(" ").map(reading => ({character: "", reading}));
  if (!readCantonese(annotation, voice, progress.speechRate, failed).played) failed();
}

function clearLocalDownload() {
  if (!localDownload) return;
  URL.revokeObjectURL(localDownload);
  localDownload = null;
}

async function playMicrosoftSpeech(text, fallback) {
  stopPlayback();
  clearLocalDownload();
  const job = new AbortController();
  microsoftSpeechJob = job;
  const voice = isMicrosoftVoice(progress.voice) ? progress.voice : progress.voice === "male" ? "msMale" : "msFemale";
  const status = document.getElementById("microsoft-status");
  const link = document.getElementById("local-download");
  if (link) link.hidden = true;
  if (status) status.textContent = "正在读取缓存或连接 Microsoft 生成粤语语音…";
  notify("正在读取缓存或连接 Microsoft 生成语音…", 0);
  let timedOut = false;
  const timeout = setTimeout(() => { timedOut = true; job.abort(); }, 85000);
  try {
    if (!native) await waveAudio.prepare();
    const output = await microsoftSpeech.speech(text, voice, progress.speechRate, job.signal);
    if (job.signal.aborted) return;
    if (!output.native) {
      const buffer = await waveAudio.decodeFile(await output.blob.arrayBuffer());
      if (job.signal.aborted) return;
      waveAudio.enqueue(buffer.getChannelData(0), buffer.sampleRate);
      localDownloadName = "粤语朗读.mp3";
      localDownload = URL.createObjectURL(output.blob);
      if (link) { link.href = localDownload; link.download = localDownloadName; link.hidden = false; }
    }
    const message = output.cached ? "已从本地缓存播放 Microsoft 语音。" : "正在播放 Microsoft 粤语语音，已保存缓存。";
    if (status) status.textContent = message;
    notify(message);
  } catch (error) {
    if (job.signal.aborted && !timedOut) {
      if (status) status.textContent = "已取消在线合成，可重新朗读。";
      toast.hidden = true;
      return;
    }
    console.warn("Microsoft synthesis failed", error);
    const message = (timedOut ? "Microsoft 在线合成超时，请检查网络后重试。" : error.message || "Microsoft 在线合成失败。") + " 已改用内置离线音色。";
    fallback();
    if (status) status.textContent = message;
    notify(message, 7000);
  } finally {
    clearTimeout(timeout);
    if (microsoftSpeechJob === job) microsoftSpeechJob = null;
  }
}

async function playLocalSpeech(text) {
  if (localSpeechJob) return;
  stopPlayback();
  clearLocalDownload();
  const link = document.getElementById("local-download");
  localDownloadName = "粤语朗读.wav";
  link.download = localDownloadName;
  link.hidden = true;
  const job = new AbortController();
  localSpeechJob = job;
  notify(localGenerating, 0);
  try {
    const speed = {slow: 0.75, normal: 1, fast: 1.25}[progress.speechRate];
    await waveAudio.prepare();
    let started = false;
    const {wav, streamed} = await localSpeech.speech(text, progress.voice, speed, job.signal, samples => {
      if (job.signal.aborted) return;
      waveAudio.enqueue(samples, 32000);
      if (!started) notify(localStreaming, 0);
      started = true;
    });
    if (job.signal.aborted) return;
    if (!streamed) {
      const audio = await waveAudio.decodeFile(await wav.arrayBuffer());
      if (job.signal.aborted) return;
      waveAudio.play(audio.getChannelData(0), audio.sampleRate, () => notify("生成完成，播放失败。"));
    }
    toast.hidden = true;
    localDownload = URL.createObjectURL(wav);
    const download = document.getElementById("local-download");
    download.href = localDownload;
    download.hidden = false;
  } catch (error) {
    if (!job.signal.aborted) {
      waveAudio.stop();
      notify(error.message || "本机语音生成失败。");
    }
  } finally {
    if (localSpeechJob === job) localSpeechJob = null;
  }
}

async function localVoiceAction(command) {
  const status = document.getElementById("local-status");
  try {
    if (command === "local-reference") {
      status.textContent = "正在读取参考录音…";
      const label = voices[progress.voice];
      const result = await localSpeech.reference(
        document.getElementById("local-reference").files[0],
        document.getElementById("local-transcript").value, progress.voice
      );
      status.textContent = `${label}参考录音已保存（${result.seconds} 秒）。`;
    } else {
      const info = await localSpeech.health();
      status.textContent = `${info.ready ? "模型已就绪" : "模型正在启动或未运行"}。男声：${info.voices.male || "未设置"}，女声：${info.voices.female || "未设置"}。`;
    }
  } catch (error) {
    status.textContent = error.message;
  }
}

function routeView() {
  const stage = stages[selectedStage];
  const current = nextLesson();
  const done = stage.lessons.filter(item => progress.passed[item.id]).length;
  const stageButtons = stages.map((item, index) =>
    `<button type="button" data-action="stage" data-value="${index}" aria-pressed="${selectedStage === index}">${item.title}</button>`
  ).join("");
  const rows = stage.lessons.map(item => lessonRow(item, current)).join("");
  return `${pageTitle("CANTONESE COURSE", "每天开口讲粤语", "从粤拼开始，听发音、拼音节，再练日常对话。")}
    <section class="hero">
      <div><div class="eyebrow">${current ? `下一站 · ${stages[current.stageIndex].title}` : "当前路线已完成"}</div>
        <h2>${current?.title || "做得好！"}</h2><p>${current?.subtitle || "继续复习，保持开口的习惯。"}</p>
        ${current ? action(`${Object.keys(progress.passed).length ? "继续学习" : "开始学习"} ${icon("arrow")}`, "lesson", current.id) : action("去自由练习", "page", "free")}
      </div><div class="hero-art">${mascot()}<span class="hello" lang="yue-HK">你好呀！</span></div>
    </section>
    ${learningSettings()}
    <div class="section-label"><h2>闯关地图</h2><span>3 个阶段 · ${lessons.length} 关</span></div>
    <div class="stage-tabs" role="group" aria-label="选择学习阶段">${stageButtons}</div>
    <section class="stage-banner ${stage.theme}"><div><span class="eyebrow">0${selectedStage + 1} / ${stage.en}</span><h3>${stage.name}</h3><p>${stage.description}</p></div><span class="stage-count" aria-label="本阶段已通关 ${done} 关">${done} / ${stage.lessons.length}</span></section>
    <ol class="route-list">${rows}</ol>`;
}

function reviewView() {
  const cards = mistakeCards();
  const title = pageTitle("REVIEW ROOM", "错题复习", "答错的表达会留在这里，复习答对后移出。");
  if (!cards.length) {
    return `${title}<section class="panel empty">${icon("book")}<h2>错题本是空的</h2><p class="muted">开始一节课，或重练已通关的课程。</p>${action("回到学习路线", "page", "route")}</section>`;
  }
  return `${title}<div class="review-cta">${action(`开始复习 · ${Math.min(roundLimit, cards.length)} 题 ${icon("arrow")}`, "review")}</div>
    <div class="review-list">${cards.map(card => `<article class="panel review-row"><div><strong>${phrase(card)}</strong><div class="ping">${card.ping}</div><p class="muted">${card.meaning} · 答错 ${progress.mistakes[card.id].count} 次</p></div>${audioButton(card)}</article>`).join("")}</div>`;
}

function progressView(xp, days, today) {
  const version = typeof native?.appVersion === "function" ? native.appVersion() : "";
  const count = lessons.filter(item => progress.passed[item.id]).length;
  const week = Array.from({length: 7}, (_, i) => {
    const date = localDay(i - 6);
    const earned = progress.days[date] || 0;
    return `<div aria-label="${date} 获得 ${earned} XP"><span>${date.slice(5).replace("-", "/")}</span><b class="${earned ? "done" : ""}">${earned ? icon("check") : "·"}</b></div>`;
  }).join("");
  return `${pageTitle("MY JOURNEY", "我的进度", "记录每一关和每一次坚持。")}
    <div class="stat-grid">
      <div class="panel">${icon("bolt")}<strong>${xp}</strong><small>累计 XP</small></div>
      <div class="panel">${icon("fire")}<strong>${days}</strong><small>连续学习天数</small></div>
      <div class="panel">${icon("trophy")}<strong>${count} / ${lessons.length}</strong><small>已通关</small></div>
    </div>
    <section class="panel"><h2>最近 7 天</h2><div class="week">${week}</div></section>
    <div class="progress-list">${stages.map((stage, index) => {
      const finished = stage.lessons.filter(item => progress.passed[item.id]).length;
      return `<section class="panel"><div class="progress-row"><strong>${stage.title} · ${stage.name}</strong><span class="fine">${finished} / ${stage.lessons.length}</span></div>${bar(finished / stage.lessons.length * 100, stage.title + "通关进度")}${action("查看路线", "stage-route", index, "secondary")}</section>`;
    }).join("")}</div>
    <section class="panel"><h2>今日目标 · ${today} / ${dailyGoal} XP</h2>${bar(today / dailyGoal * 100, "今日经验值进度")}</section>
    <section class="panel about"><h2>关于课程</h2><p class="fine">课程采用香港粤语常见口语、繁体例句和香港语言学学会粤拼。完成课程或复习可获得 XP，学习数据保存在此设备。</p><p class="fine">课程内置粤语合成音频，可以离线点读。</p>${version ? `<p class="fine">App 版本 ${escapeHtml(version)}</p>` : ""}</section>`;
}

function studyCard(card, button = audioButton(card), className = "") {
  return `<article class="panel study-card ${className}"><div><strong class="annotation" lang="yue-HK">${rubyText(courseAnnotation(card.text, card.ping))}</strong><p class="muted">${card.meaning}</p></div>${button}</article>`;
}

function toneStudyGroup(group, title, description) {
  const explicitVoices = native && group === "mnemonics" && !isMicrosoftVoice(progress.voice);
  const cards = toneGuide[group].map(([text, ping, meaning], index) => {
    const id = `${group}:${index}`;
    const label = "跟读「" + text + "」";
    if (explicitVoices) {
      const buttons = `<div class="tone-voice-actions" role="group" aria-label="${escapeHtml(label)}">
        ${action(`${icon("audio")} 女声示范`, "tone-read", `${id}:female`)}
        ${action("男声", "tone-read", `${id}:male`, "secondary")}
      </div>`;
      return studyCard({text, ping, meaning}, buttons, "tone-demo-card");
    }
    return studyCard({text, ping, meaning}, audioButton({id}, label, "tone-read"));
  });
  return `<section class="tone-study"><h2>${title}</h2><p class="muted">${description}</p>
    <div class="study-cards">${cards.join("")}</div></section>`;
}

function toneRecordingStudy() {
  const names = ["阴平", "阴上", "阴去", "阳平", "阳上", "阳去", "阴入", "中入", "阳入"];
  return `<section class="tone-study" aria-label="九声六调口诀">
    <h2>九声六调口诀</h2>
    <p class="fine">上方可切换朗读音色。选 WanLung 男声或 HiuMaan 女声可听本课收录的录音。卡片下方是粤拼调号，三个入声仍标 1、3、6。</p>
    <div class="jyutping-study">${toneRecordingGroups.map(({title, phraseId, examples, note}, index) => `
      <details class="panel jyutping-group"${index === 0 ? " open" : ""}>
        <summary>${title}</summary>
        ${note ? `<p class="fine">${note}</p>` : ""}
        ${phraseId ? action(`${icon("audio")} 整句跟读`, "tone-recording", phraseId, "secondary") : ""}
        <div class="jyutping-samples">${examples.map(({id, text, ping, tone}) => `
          <button type="button" class="jyutping-sample" data-action="tone-recording" data-value="${id}"
            aria-label="播放 ${text} ${ping}，${names[tone - 1]}">
            <strong>${tone} · ${names[tone - 1]}</strong><span lang="yue-HK">${text}</span>
            <span class="ping">${ping}</span>${icon("audio")}
          </button>`).join("")}</div>
      </details>`).join("")}</div>
  </section>`;
}

function jyutpingStudy(entry) {
  const sections = entry.sections.map(([title, samples], index) => `
    <details class="panel jyutping-group"${index === 0 ? " open" : ""}>
      <summary>${title}</summary>
      <div class="jyutping-samples">${samples.map(([part, text, ping]) => ping ? `
        <button type="button" class="jyutping-sample" data-action="jyutping-read" data-value="${ping}"
          aria-label="播放 ${ping}${text ? " " + text : ""}">
          <strong>${part}</strong><span lang="yue-HK">${text || "音节示例"}</span>
          <span class="ping">${ping}</span>${icon("audio")}
        </button>` : `
        <div class="jyutping-sample jyutping-reference" role="note">
          <strong>${part}</strong><span>${text}</span><span class="ping">无官方字例</span>
        </div>`).join("")}</div>
    </details>`).join("");
  return `<section class="jyutping-study" aria-label="点读示范">${sections}
    ${entry.note ? `<p class="fine">${entry.note}</p>` : ""}
    <p class="fine jyutping-sources">参考 ${native ? "粤语拼音网 · 香港语言学学会粤拼方案"
      : '<a href="https://cantonesepinyin.com/guide" target="_blank" rel="noopener noreferrer">粤语拼音网</a> · <a href="https://jyutping.org/jyutping/" target="_blank" rel="noopener noreferrer">香港语言学学会粤拼方案</a>'}</p>
  </section>`;
}

function studyView() {
  const stage = stages[lesson.stageIndex];
  const mode = difficulties[progress.difficulty];
  const free = isFreePractice(lesson);
  return `<main class="flow">
    <header class="flow-head">${closeButton()}<span class="eyebrow">${free ? "自由练习" : `${stage.title} / 第 ${stage.lessons.indexOf(lesson) + 1} 关`}</span></header>
    ${pageTitle(lesson.challenge ? "CHECKPOINT" : "LESSON PREVIEW", lessonTitle(lesson), lesson.subtitle)}
    <section class="panel tip"><h2>${icon("info")}${lesson.challenge ? "通关规则" : "开口提示"}</h2>
      <p>${lesson.challenge ? "每轮 8 题，涵盖本阶段各个主题。" : lesson.tip}</p>
    </section>
    ${lesson.challenge ? "" : `<section class="panel study-audio">${audioSettings()}</section>`}
    ${lesson.id === "1-2" ? `<div class="tone-voice-actions tone-sequence">${action(`${icon("audio")} 连听六个声调`, "jyutping-read", "fu1 fu2 fu3 fu4 fu5 fu6", "secondary")}</div>` : ""}
    ${lesson.challenge ? "" : lesson.sections ? jyutpingStudy(lesson)
      : `<div class="study-cards">${lesson.cards.map(card => studyCard(card)).join("")}</div>`}
    ${lesson.id === "1-2" ? toneRecordingStudy() + toneStudyGroup("entering", "三个入声", "入声音节用 -p、-t 或 -k 收尾。传统第 7、8、9 声，在粤拼中分别沿用 1、3、6。先听长一点的「夫、副、父」，再对比短促收尾的「七、八、十」。") +
      toneStudyGroup("mnemonics", "顺口溜跟读", "先慢速听，再按粤拼数字逐字跟读，体会高低和升降。") : ""}
    <div class="study-start">
      <div>${difficultyPicker()}<p class="fine">${difficultyNote(mode, free)}</p></div>
      ${action(`开始${lesson.challenge ? "挑战" : "练习"} ${icon("arrow")}`, "start")}
    </div>
  </main>`;
}

function shuffle(values) {
  const shuffled = values.slice();
  for (let index = shuffled.length - 1; index > 0; index--) {
    const other = Math.floor(Math.random() * (index + 1));
    [shuffled[index], shuffled[other]] = [shuffled[other], shuffled[index]];
  }
  return shuffled;
}

function cardLesson(card) {
  return lessons.find(item => card.id.startsWith(item.id + "-"));
}

function questionFor(card, mode) {
  const source = cardLesson(card);
  const type = card.spelling ? "spelling" : card.tone ? "tone" : card.parts ? "build" : card.scene ? "scene" : card.listen ? "listen" : "meaning";
  if (type === "build") {
    let words = shuffle(card.parts.map((_, i) => i));
    if (words.every((word, i) => word === i)) words = words.slice(1).concat(words[0]);
    return {card, type, words};
  }
  const display = other => type === "spelling" ? other.spelling.answer : type === "scene" ? other.text : other.meaning;
  const distractors = [...new Set(shuffle(source.cards.filter(other => other !== card)).map(display))]
    .filter(label => label !== display(card)).slice(0, mode.options - 1);
  return {card, type, answer: display(card), choices: shuffle([display(card), ...distractors])};
}

function challengeCards(item) {
  const stageLessons = stages[item.stageIndex].lessons.filter(entry => !entry.challenge && !entry.sections);
  const groups = stageLessons.map(entry => shuffle(entry.cards));
  return shuffle([...groups.map(group => group[0]), ...shuffle(groups).slice(0, 3).map(group => group[1])]);
}

function startRound(review = false) {
  const cards = review ? mistakeCards().slice(0, roundLimit) : lesson.challenge ? challengeCards(lesson) : shuffle(lesson.cards);
  if (!cards.length) return;
  const mode = difficulties[progress.difficulty];
  const free = !review && isFreePractice(lesson);
  round = {
    review, free, mode, questions: cards.map(card => questionFor(card, mode)),
    index: 0, selected: null, words: [], hearts: review || free ? null : mode.hearts,
    correct: 0, feedback: null
  };
  forceReading = false;
  setScreen("quiz");
}

function closeButton() {
  return '<button type="button" class="icon-btn" data-action="close" aria-label="返回">' + icon("close") + "</button>";
}

function showClipFailure(clipId) {
  if (clipId !== playingClip) return;
  const question = screen === "quiz" ? round.questions[round.index] : null;
  const offlineVoice = microsoftVoices[progress.voice]?.fallback || progress.voice;
  if (question?.type === "listen" && speechClipId(question.card.id, offlineVoice) === clipId && !round.feedback) {
    forceReading = true;
    render();
    notify("这段音频暂时无法播放，已显示原句和粤拼。");
    return;
  }
  notify("这段音频暂时无法播放，请重试。");
}

function readBackupClip(clipId) {
  if (clipId !== playingClip) return;
  if (playingFallback) {
    playingFallback();
    return;
  }
  const variant = /-(male|female)-(slow|normal|fast)$/.exec(clipId);
  const id = variant ? clipId.slice(0, variant.index) : clipId;
  const [, voice, speed] = variant || ["", "male", "normal"];
  const card = cardsById.get(id) || activeSong?.lines?.find(line => line.id === id)
    || toneMnemonics.find(line => line.id === id);
  const failed = () => showClipFailure(clipId);
  if (!card || !readCantonese(courseAnnotation(card.text, card.ping), voice, speed, failed).played) {
    failed();
  }
}

function playCourseReading(card, voice = progress.voice) {
  if (isMicrosoftVoice(voice)) playMicrosoftClip(card.id, voice, offlineVoice => playCourseReading(card, offlineVoice));
  else playBundledAudio(speechClipId(card.id, voice));
}

function playToneRecording(id, voice = progress.voice) {
  const entry = toneRecordings.get(id);
  if (!entry) return;
  const annotation = courseAnnotation(entry.text, entry.ping);
  if (isMicrosoftVoice(voice)) {
    playMicrosoftClip(id, voice, offlineVoice => playOfflineReading(annotation, offlineVoice));
  } else playOfflineReading(annotation, voice);
}

window.yueAudioFailed = clipId => {
  if (clipId !== playingClip) return;
  if (audioPlayer === native) {
    assetAudio.playAudio(clipId, () => readBackupClip(clipId));
  } else {
    readBackupClip(clipId);
  }
};

function quizView() {
  const {questions, index, mode, hearts, feedback} = round;
  const question = questions[index];
  const {card, type} = question;
  const listening = type === "listen" && !forceReading;
  const spellingListening = card.spelling?.listening && !forceReading;
  const kinds = {
    spelling: [spellingListening ? "粤拼听辨" : "粤拼认读",
      spellingListening ? "听一听，选出对应的粤拼" : `选出正确的${card.spelling?.part || "粤拼"}`],
    tone: ["粤拼声调", "这个音节是第几声？"],
    build: ["词块组句", "拼出本课学过的粤语句子"],
    scene: ["情景对话", "这个时候怎么说？"],
    listen: listening ? ["听力理解", "听发音，选出普通话意思"] : ["读句理解", "选出这句粤语的意思"],
    meaning: ["认词辨义", "选出这句粤语的意思"]
  };
  let prompt = type === "build" ? card.meaning : type === "scene" ? card.scene : type === "tone" ? card.ping
    : listening ? "点一下听粤语"
    : `${phrase(card)}${type === "meaning" && mode === difficulties.hard ? "" : `<span class="ping"> ${card.ping}</span>`}`;
  if (type === "spelling") {
    prompt = spellingListening ? "点一下听粤语" : phrase(card);
    if (card.spelling.part !== "完整粤拼") prompt += ` <span class="ping">${card.ping}</span>`;
  }
  const allowAudio = type === "spelling" ? spellingListening : type !== "build" && type !== "scene" && type !== "tone";
  let options;
  if (type === "build") {
    const word = (id, inBank) => {
      const used = inBank && round.words.includes(id);
      return `<button type="button" lang="yue-HK" class="word ${used ? "used" : ""}" data-action="${inBank ? "word" : "unword"}" data-value="${id}" ${feedback || used ? "disabled" : ""}>${card.parts[id]}</button>`;
    };
    options = `<div class="word-zone" aria-label="已选词块">${round.words.length ? round.words.map(id => word(id, false)).join("") : '<span class="muted">点选下方词块放到这里</span>'}</div>
      <div class="word-bank" aria-label="可选词块">${question.words.map(id => word(id, true)).join("")}</div>`;
  } else {
    options = `<div class="choices" role="group" aria-label="选择答案">${question.choices.map((label, position) => {
      const picked = round.selected === position;
      const status = feedback ? label === question.answer ? "correct" : picked ? "wrong" : "" : picked ? "selected" : "";
      return `<button type="button" class="choice ${status}" data-action="select" data-value="${position}" aria-pressed="${picked}" ${feedback ? "disabled" : ""}>
        <span class="choice-key">${"ABCD"[position]}</span><span ${type === "scene" ? 'lang="yue-HK"' : ""}>${label}</span>
      </button>`;
    }).join("")}</div>`;
  }
  const ready = type === "build" ? round.words.length === card.parts.length : round.selected !== null;
  const feedbackView = feedback ? `<section class="feedback ${feedback.correct ? "" : "wrong"}" aria-live="polite">
    <div class="feedback-head"><strong>${feedback.correct ? "答对了！" : "再记一下"}</strong>${audioButton(card)}</div>
    <p>${phrase(card)} · ${card.ping} · ${card.meaning}</p>
    </section>` : "";
  return `<main class="flow">
    <header class="flow-head">${closeButton()}${bar((index + (feedback ? 1 : 0)) / questions.length * 100, "练习进度")}
      <span class="step">${index + 1} / ${questions.length}</span>${hearts === null ? "" : `<span class="hearts" aria-label="剩余 ${hearts} 颗心">${icon("heart")}${hearts}</span>`}
    </header>
    <div class="quiz-title"><p class="eyebrow muted">${kinds[type][0]} · ${mode.label}</p><h1 tabindex="-1">${kinds[type][1]}</h1></div>
    <section class="panel prompt">${allowAudio ? audioButton(card) : ""}<strong>${prompt}</strong></section>
    ${options}${feedbackView}
    <div class="flow-actions">${feedback ? action(roundEnded() ? "查看结果" : "继续", "next") : action("检查答案", "submit", "", "primary", !ready)}</div>
  </main>`;
}

function roundEnded() {
  return round.index + 1 === round.questions.length || round.hearts === 0;
}

function submitAnswer() {
  if (round.feedback) return;
  const question = round.questions[round.index];
  const {card, type} = question;
  if (type === "build" ? round.words.length !== card.parts.length : round.selected === null) return;
  const correct = type === "build" ? round.words.every((id, index) => card.parts[id] === card.parts[index])
    : question.choices[round.selected] === question.answer;
  round.feedback = {correct};
  if (correct) {
    round.correct++;
    if (round.review && progress.mistakes[card.id]) {
      delete progress.mistakes[card.id];
      saveProgress();
    }
  } else {
    if (round.hearts !== null) round.hearts--;
    progress.mistakes[card.id] = {count: (progress.mistakes[card.id]?.count || 0) + 1, time: Date.now()};
    saveProgress();
  }
  render();
  app.querySelector(".feedback").scrollIntoView({block: "nearest"});
  focusAction("next");
}

function finishRound() {
  const total = round.questions.length;
  const passed = round.review || (round.hearts !== 0 && round.correct * 100 >= round.mode.score * total);
  const first = !round.review && passed && !progress.passed[lesson.id];
  const xp = !passed ? 0 : round.review ? round.correct : first ? lesson.challenge ? 30 : 20 : 5;
  if (passed && !round.review) {
    progress.passed[lesson.id] = Math.max(progress.passed[lesson.id] || 0, Math.round(round.correct / total * 100));
  }
  if (xp) {
    const day = localDay();
    progress.days[day] = (progress.days[day] || 0) + xp;
    saveProgress();
  }
  result = {passed, first, xp, correct: round.correct, total, review: round.review};
  setScreen("result");
}

function resultView() {
  const {passed, first, xp, correct, total, review} = result;
  const upcoming = nextLesson();
  const title = review ? "复习完成" : round.free ? passed ? "达到练习目标！" : "练习完成" : passed ? "成功通关！" : "再试一次";
  const summary = review ? `本轮复习移除了 ${correct} 道错题。`
    : passed ? `已完成「${lessonTitle(lesson)}」${first ? "" : "的重练"}。`
    : difficultyNote(round.mode, round.free);
  const mainAction = review ? action("返回错题本", "page", "review") :
    round.free ? action("再练一轮", "start") :
    !passed ? action("重新学习", "lesson", lesson.id) :
      upcoming ? action(`继续路线 ${icon("arrow")}`, "lesson", upcoming.id) : action("查看学习进度", "page", "progress");
  const secondaryAction = review ? "" : round.free ? action("自由练习", "page", "free", "secondary") : !passed && mistakeCards().length
    ? action("复习错题", "page", "review", "secondary")
    : action("学习路线", "page", "route", "secondary");
  return `<main class="flow result">
    <header class="flow-head">${closeButton()}<span class="eyebrow">练习结果</span></header>
    ${mascot()}<h1 tabindex="-1">${title}</h1><p class="muted">${summary}</p>
    <div class="stat-grid">
      <div class="panel">${icon("check")}<strong>${correct} / ${total}</strong><small>答对题数</small></div>
      <div class="panel">${icon("star")}<strong>${Math.round(correct / total * 100)}%</strong><small>全轮得分</small></div>
      <div class="panel">${icon("bolt")}<strong>+${xp}</strong><small>本轮 XP</small></div>
    </div>
    <div class="flow-actions">${mainAction}${secondaryAction}</div>
  </main>`;
}

function mountControls(container, html) {
  container.innerHTML = html;
  for (const button of container.querySelectorAll("button[data-action]")) {
    button.addEventListener("click", handleActionClick);
  }
  const form = container.querySelector("#language-form");
  if (form) form.addEventListener("submit", submitLanguage);
}

function render(next = screen) {
  if (unmountVideoSong) {
    unmountVideoSong();
    unmountVideoSong = null;
  }
  const views = {home, study: studyView, quiz: quizView, result: resultView, song: songView, voices: voiceLibraryView};
  mountControls(app, views[next]());
  if (next === "song" && activeSong.video) {
    unmountVideoSong = mountVideoSong(app.querySelector(".video-song"), activeSong);
  }
  screen = next;
}

function stopPlayback() {
  app.querySelector(".video-song video")?.pause();
  if (microsoftSpeechJob) {
    microsoftSpeechJob.abort();
    microsoftSpeechJob = null;
    toast.hidden = true;
  }
  if (localSpeechJob) {
    localSpeechJob.abort();
    localSpeechJob = null;
    if (toast.textContent === localGenerating || toast.textContent === localStreaming) toast.hidden = true;
  }
  playingClip = null;
  playingFallback = null;
  readingAudio.stop();
  assetAudio.stopAudio();
  if (audioPlayer !== assetAudio) {
    try {
      audioPlayer.stopAudio();
    } catch (error) {
      console.warn("Could not stop bundled audio", error);
    }
  }
  if (audioPlayer !== window.YueDesktopAudio) waveAudio.stop();
}

function playBundledAudio(clipId, fallback) {
  stopPlayback();
  playingClip = clipId;
  playingFallback = fallback;
  if (audioPlayer === assetAudio) {
    assetAudio.playAudio(clipId, () => readBackupClip(clipId));
  } else {
    try {
      audioPlayer.playAudio(clipId);
    } catch (error) {
      window.yueAudioFailed(clipId);
    }
  }
}

function setScreen(next) {
  stopPlayback();
  render(next);
  window.scrollTo(0, 0);
  app.querySelector("h1")?.focus({preventScroll: true});
}

function showPage(next) {
  page = next;
  setScreen("home");
}

function openLesson(id) {
  const entry = lessons.find(item => item.id === id);
  if (!entry) return;
  lesson = entry;
  if (page === "route") selectedStage = entry.stageIndex;
  setScreen("study");
}

function closeFlow() {
  if (screen === "voices") {
    setScreen(voiceLibraryReturn.screen);
    window.scrollTo(0, voiceLibraryReturn.top);
    focusAction("open-voices");
    return;
  }
  if (screen !== "quiz") {
    setScreen("home");
    return;
  }
  dialogFocus = document.activeElement;
  mountControls(overlay, `<section class="panel dialog" role="dialog" aria-modal="true" aria-labelledby="exit-title">
    <h2 id="exit-title">退出这轮练习？</h2><p class="muted">本轮答题进度会结束，已记下的错题会保留。</p>
    <div class="flow-actions">${action("继续练习", "cancel-exit", "", "secondary")}${action("退出", "exit")}</div>
  </section>`);
  app.inert = true;
  overlay.hidden = false;
  overlay.querySelector("button").focus();
}

function hideDialog() {
  overlay.hidden = true;
  app.inert = false;
  dialogFocus?.focus();
}

window.yueBack = () => {
  if (!overlay.hidden) hideDialog();
  else if (screen !== "home") closeFlow();
  else if (page !== "route") showPage("route");
  else if (native) native.closeApp();
};

function focusAction(name, value) {
  app.querySelector(`[data-action="${name}"]${value === undefined ? "" : `[data-value="${value}"]`}`)?.focus({preventScroll: true});
}

function updateChoice(command, value) {
  if (round.feedback) return;
  if (command === "select") round.selected = value;
  if (command === "word" && !round.words.includes(value)) round.words.push(value);
  if (command === "unword") round.words = round.words.filter(id => id !== value);
  render();
  focusAction(command === "word" ? "unword" : command === "unword" ? "word" : command, value);
}

function handleActionClick(event) {
  const button = event.currentTarget;
  if (button.disabled) return;
  if (!overlay.hidden && !overlay.contains(button)) return;
  const {action: command, value} = button.dataset;
  try {
    runAction(command, value);
  } catch (error) {
    console.error("App action failed", command, error);
    const label = (button.getAttribute("aria-label") || button.textContent.trim()).slice(0, 16);
    notify(`「${label}」暂时无法完成，请重试。`);
  }
}

function runAction(command, value) {
  switch (command) {
    case "page": showPage(value); break;
    case "stage": selectedStage = Number(value); render(); focusAction("stage", value); break;
    case "stage-route": selectedStage = Number(value); showPage("route"); break;
    case "lesson": openLesson(value); break;
    case "start": startRound(); break;
    case "review": startRound(true); break;
    case "audio": {
      const card = cardsById.get(value) || activeSong?.lines?.find(line => line.id === value);
      if (card?.spelling) playJyutping(card.ping, card);
      else if (card) playCourseReading(card);
      break;
    }
    case "jyutping-read": playJyutping(value); break;
    case "open-voices":
      voiceLibraryReturn = {screen, top: window.scrollY};
      setScreen("voices");
      break;
    case "voice-select":
      if (isMicrosoftVoice(value) && !microsoftVoiceAvailable(value)) break;
      stopPlayback();
      progress.voice = value;
      if (!isMicrosoftVoice(value) && progress.speechEngine === "microsoft") progress.speechEngine = "builtin";
      saveProgress();
      render();
      focusAction("voice-select", value);
      break;
    case "voice-preview":
      if (isMicrosoftVoice(value) && !microsoftCourseVoiceAvailable(value) && microsoftToneVoiceAvailable(value)) {
        playToneRecording(toneRecordingGroups[0].phraseId, value);
      } else playCourseReading(voiceComparison, value);
      break;
    case "voice-check": {
      const sample = voiceChecks[Number(value)];
      if (sample.id) playCourseReading(sample);
      else if (isMicrosoftVoice(progress.voice)) playJyutping(sample.ping);
      else playOfflineReading(courseAnnotation(sample.text, sample.ping));
      break;
    }
    case "voice-local-check":
      progress.speechEngine = "sovits";
      saveProgress();
      languageMode = "annotate";
      languageInput = voiceChecks.map(sample => sample.id ? sample.text : `${sample.text}。`).join("\n");
      languageResult = null;
      showPage("language");
      processLanguage();
      break;
    case "voice-online-check":
      progress.speechEngine = "microsoft";
      if (!isMicrosoftVoice(progress.voice)) progress.voice = progress.voice === "male" ? "msMale" : "msFemale";
      saveProgress();
      languageMode = "annotate";
      languageInput = "你好，我哋一齊學廣東話。";
      languageResult = null;
      showPage("language");
      break;
    case "voice-local-reference": {
      showPage("language");
      const settings = app.querySelector(".local-voice");
      settings.open = true;
      settings.scrollIntoView({block: "nearest"});
      break;
    }
    case "test-audio":
      stopPlayback();
      try {
        native.testAudio();
      } catch (error) {
        notify("暂时无法启动声音测试。");
      }
      break;
    case "tone-read": {
      const [group, index, voice = progress.voice] = value.split(":");
      if (group === "mnemonics" && voice === "female") {
        playBundledAudio(speechClipId(toneMnemonics[index].id, voice));
        break;
      }
      const [text, ping] = toneGuide[group][index];
      const annotation = courseAnnotation(text, ping);
      if (isMicrosoftVoice(voice)) {
        playMicrosoftClip(`tone-${group}-${index}`, voice, offlineVoice => playOfflineReading(annotation, offlineVoice));
      } else playOfflineReading(annotation, voice);
      break;
    }
    case "tone-recording": playToneRecording(value); break;
    case "song":
      activeSong = availableSongs.find(song => song.id === value);
      setScreen("song");
      break;
    case "language-example":
      languageInput = languageModes[languageMode].example;
      document.getElementById("language-input").value = languageInput;
      processLanguage();
      break;
    case "language-read": playLanguageReading(); break;
    case "local-reference":
    case "local-health": localVoiceAction(command); break;
    case "song-audio": playBundledAudio(value); break;
    case "stop-audio": stopPlayback(); break;
    case "close": closeFlow(); break;
    case "cancel-exit": hideDialog(); break;
    case "exit": hideDialog(); setScreen("home"); break;
    case "select":
    case "word":
    case "unword": updateChoice(command, Number(value)); break;
    case "submit": submitAnswer(); break;
    case "next":
      if (!round.feedback) break;
      if (roundEnded()) {
        finishRound();
      } else {
        round.index++;
        round.selected = null;
        round.words = [];
        round.feedback = null;
        forceReading = false;
        setScreen("quiz");
      }
      break;
  }
}
document.addEventListener("change", event => {
  if (event.target.id === "language-mode") {
    stopPlayback();
    languageMode = event.target.value;
    languageResult = null;
    render();
    document.getElementById("language-mode").focus({preventScroll: true});
    return;
  }
  const {setting} = event.target.dataset;
  if (setting === "startStage") {
    progress.startStage = Number(event.target.value);
    selectedStage = nextLesson()?.stageIndex ?? progress.startStage;
  } else if (setting === "difficulty") {
    progress.difficulty = event.target.value;
  } else if (setting === "voice" || setting === "speechRate" || setting === "speechEngine") {
    stopPlayback();
    progress[setting] = event.target.value;
    if (setting === "speechEngine" && progress.speechEngine === "microsoft" && !isMicrosoftVoice(progress.voice)) {
      progress.voice = progress.voice === "male" ? "msMale" : "msFemale";
    } else if (setting === "voice" && !isMicrosoftVoice(progress.voice) && progress.speechEngine === "microsoft") {
      progress.speechEngine = "builtin";
    }
  } else {
    return;
  }
  saveProgress();
  render();
  app.querySelector(`[data-setting="${setting}"]`)?.focus({preventScroll: true});
});
document.addEventListener("input", event => {
  if (event.target.id !== "language-input") return;
  stopPlayback();
  languageInput = event.target.value;
  languageResult = null;
  document.getElementById("language-result").hidden = true;
});
function submitLanguage(event) {
  event.preventDefault();
  languageInput = event.currentTarget.querySelector("#language-input").value;
  try {
    processLanguage();
  } catch (error) {
    console.error("Language processing failed", error);
    notify("暂时无法处理文字，请重试。");
  }
}
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && (screen !== "home" || !overlay.hidden)) window.yueBack();
  if (event.key === "Tab" && !overlay.hidden) {
    const [first, last] = overlay.querySelectorAll("button");
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  }
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stopPlayback();
  else if (screen === "home") render();
});
render();
