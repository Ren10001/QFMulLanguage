"use strict";

const assert = require("node:assert/strict");
const {spawn} = require("node:child_process");
const {mkdirSync, mkdtempSync, readFileSync, readdirSync, writeFileSync} = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

const root = path.resolve(__dirname, "..");
const build = path.join(root, "build");
mkdirSync(build, {recursive: true});
const args = process.argv.slice(2);
const testLocal = args.includes("--local");
const testAndroidAssets = args.includes("--android-assets");
const browser = spawn(args.find(arg => !arg.startsWith("--")) || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", [
  "--headless", "--no-first-run", "--disable-background-networking", "--disable-gpu", "--mute-audio",
  "--autoplay-policy=user-gesture-required",
  "--remote-debugging-pipe", "--user-data-dir=" + mkdtempSync(path.join(build, "chrome-")), "about:blank"
], {stdio: ["ignore", "ignore", "inherit", "pipe", "pipe"], windowsHide: true});

let sessionId;
let nextId = 0;
let buffer = "";
const pending = new Map();
const errors = [];
browser.stdio[4].setEncoding("utf8");
browser.stdio[4].on("data", chunk => {
  buffer += chunk;
  let end;
  while ((end = buffer.indexOf("\0")) !== -1) {
    const message = JSON.parse(buffer.slice(0, end));
    buffer = buffer.slice(end + 1);
    if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
    if (!pending.has(message.id)) continue;
    const {resolve, reject} = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) reject(new Error(JSON.stringify(message.error)));
    else resolve(message.result);
  }
});
function disconnected(error) {
  for (const {reject} of pending.values()) reject(error);
  pending.clear();
}
browser.on("error", disconnected);
browser.on("exit", code => disconnected(new Error("Chrome closed: " + code)));

function send(method, params = {}, useSession = true) {
  const id = ++nextId;
  return new Promise((resolve, reject) => {
    pending.set(id, {resolve, reject});
    browser.stdio[3].write(JSON.stringify({id, method, params, sessionId: useSession ? sessionId : undefined}) + "\0");
  });
}

async function run(expression) {
  const response = await send("Runtime.evaluate", {expression, returnByValue: true, awaitPromise: true});
  if (response.exceptionDetails) throw new Error(response.exceptionDetails.exception.description);
  return response.result.value;
}

async function screenshot(name) {
  const {data} = await send("Page.captureScreenshot");
  writeFileSync(path.join(build, name + ".png"), Buffer.from(data, "base64"));
}

async function controlPoint(selector) {
  return run(`
    (() => {
      const control = document.querySelector(${JSON.stringify(selector)});
      control.scrollIntoView({block: "center"});
      const rect = control.getBoundingClientRect();
      const x = rect.x + rect.width / 2;
      const y = rect.y + rect.height / 2;
      const hit = document.elementFromPoint(x, y);
      if (!control.contains(hit)) throw new Error(JSON.stringify({selector: ${JSON.stringify(selector)}, x, y,
        width: innerWidth, height: innerHeight, scrollY, hit: hit?.outerHTML.slice(0, 150)}));
      return {x, y};
    })()
  `);
}

async function pointerClick(selector) {
  const {x, y} = await controlPoint(selector);
  await send("Input.dispatchMouseEvent", {type: "mousePressed", x, y, button: "left", clickCount: 1});
  await send("Input.dispatchMouseEvent", {type: "mouseReleased", x, y, button: "left", clickCount: 1});
}

async function touchTap(selector) {
  const point = await controlPoint(selector);
  await send("Input.dispatchTouchEvent", {type: "touchStart", touchPoints: [point]});
  await send("Input.dispatchTouchEvent", {type: "touchEnd", touchPoints: []});
}

async function playFromPointer(selector, attempts = 20) {
  await run("window.lastPlayback = null");
  await pointerClick(selector);
  return run(`
    (async () => {
      for (let attempt = 0; attempt < ${attempts}; attempt++) {
        await new Promise(resolve => setTimeout(resolve, 75));
        const source = window.lastPlayback;
        if (source?.context.state === "running" && source.context.currentTime > 0
          && source.buffer.getChannelData(0).some(sample => Math.abs(sample) > .05)) {
          return source.buffer.duration;
        }
      }
      const source = window.lastPlayback;
      throw new Error(JSON.stringify({error: document.querySelector("#toast").textContent, state: source?.context.state}));
    })()
  `);
}

async function waitForApp() {
  for (let i = 0; i < 40; i++) {
    if (await run("!window.reloading && !!document.querySelector('[data-action=lesson]')").catch(() => false)) return;
    await new Promise(resolve => setTimeout(resolve, 80));
  }
  throw new Error("App did not render: " + errors.map(error => error.exception?.description || error.text).join("\n"));
}

async function testLostSong(tap, embedded) {
  await run(`click("page", "songs")`);
  await tap('[data-action="song"][data-value="lost-song"]');
  assert.equal(await run(`document.querySelector("h1").textContent`), "迷失的歌");
  assert.equal(await run(`
    lostSong.lines.every(line => Array.from(line.zh.replace(/ /g, "")).length === line.py.length)
      && document.querySelectorAll(".video-song-list [data-line]").length === 12
      && !document.querySelector(".video-song-below").hidden
  `), true);
  assert.equal(await run(`(async () => {
    const video = document.querySelector(".video-song video");
    for (let attempt = 0; !video.readyState && !video.error && attempt < 40; attempt++) {
      await new Promise(resolve => setTimeout(resolve, 75));
    }
    if (video.error) throw new Error(video.error.message);
    return video.duration > 59 && video.duration < 62 && video.videoWidth === 720
      && (video.src.startsWith("blob:") === ${embedded});
  })()`), true);
  assert.deepEqual(await run(`
    [...document.querySelectorAll(".video-song-list .video-song-time")].map(item => item.textContent)
  `), ["00:02.5", "00:10", "00:17", "00:25", "00:31", "00:40", "00:47", "00:53.5",
    ...Array(4).fill("超出片段")]);
  assert.equal(await run(`document.querySelectorAll(".video-song-list [data-line]:disabled").length`), 4);
  await tap('[data-lyrics="chars"]');
  assert.equal(await run(`document.querySelectorAll('.video-song-list [data-line="0"] .video-song-char').length`), 14);
  await tap('[data-lyrics="alternate"]');
  assert.equal(await run(`document.querySelector(".video-song-list .video-song-alt").textContent`), "/saang1");
  await tap('[data-lyrics="ping"]');
  assert.equal(await run(`document.querySelectorAll(".video-song .video-song-ping").length`), 0);
  await tap('[data-lyrics="ping"]');
  await tap('[data-lyrics="overlay"]');
  assert.equal(await run(`document.querySelector(".video-song-below").hidden`), true);
  await tap('[data-lyrics="hide"]');
  await tap('[data-lyrics="show"]');
  await tap('.video-song-overlay [data-line="0"]');
  assert.equal(await run(`(async () => {
    const video = document.querySelector(".video-song video");
    for (let attempt = 0; attempt < 40; attempt++) {
      if (!video.paused && video.currentTime > 2.5 && video.currentTime < 3.5
        && document.querySelector('.video-song-overlay [data-line="0"]').classList.contains("active")) return true;
      await new Promise(resolve => setTimeout(resolve, 75));
    }
    return false;
  })()`), true);
  await tap('[data-lyrics="overlay"]');
  await tap('.video-song-list [data-line="7"]');
  assert.equal(await run(`(async () => {
    const video = document.querySelector(".video-song video");
    for (let attempt = 0; attempt < 40; attempt++) {
      if (video.currentTime > 53.5 && video.currentTime < 54.5
        && document.querySelector('.video-song-list [data-line="7"]').classList.contains("active")) return true;
      await new Promise(resolve => setTimeout(resolve, 75));
    }
    return false;
  })()`), true);
  if (embedded) {
    await run("window.scrollTo(0, 0)");
    await screenshot("mobile-lost-song");
  }
  assert.equal(await run(`
    const video = document.querySelector(".video-song video");
    click("close");
    video.paused && !video.isConnected && screen === "home" && page === "songs"
  `), true);
}

async function testQianqian(tap, embedded) {
  await tap('[data-action="song"][data-value="song-featured"]');
  assert.equal(await run(`document.querySelector("h1").textContent`), "千千阕歌");
  assert.equal(await run(`
    qianqianSong.lines.every(line => Array.from(line.zh.replace(/ /g, "")).length === line.py.length)
      && qianqianSong.cues.every((time, i, cues) => !i || time > cues[i - 1])
      && qianqianSong.lines.length === qianqianSong.cues.length
      && document.querySelectorAll(".video-song-list [data-line]").length === 36
  `), true);
  assert.equal(await run(`(async () => {
    const video = document.querySelector(".video-song video");
    for (let attempt = 0; !video.readyState && !video.error && attempt < 40; attempt++) {
      await new Promise(resolve => setTimeout(resolve, 75));
    }
    if (video.error) throw new Error(video.error.message);
    return video.duration > 297 && video.duration < 298 && video.videoWidth === 1280
      && (video.src.startsWith("blob:") === ${embedded});
  })()`), true);
  await tap('[data-lyrics="alternate"]');
  assert.equal(await run(`document.querySelector('.video-song-list [data-line="12"] .video-song-alt').textContent`),
    "/hang6/hong4");
  for (const [index, time] of [[0, 17.2], [35, 269.1]]) {
    await tap(`.video-song-list [data-line="${index}"]`);
    assert.equal(await run(`(async () => {
      const video = document.querySelector(".video-song video");
      for (let attempt = 0; attempt < 40; attempt++) {
        if (!video.paused && video.currentTime >= ${time} + .1 && video.currentTime < ${time} + 1
          && document.querySelector('.video-song-list [data-line="${index}"]').classList.contains("active")) return true;
        await new Promise(resolve => setTimeout(resolve, 75));
      }
      return false;
    })()`), true);
  }
  await run(`click("close")`);
}

async function testNativeSongVideo() {
  await run(`
    window.videoRequests = [];
    Object.assign(YueNative, {
      openSongVideo(id, asset) { videoRequests.push(["open", id, asset]); return true; },
      seekSongVideo(id, millis) { videoRequests.push(["seek", id, millis]); },
      closeSongVideo(id) { videoRequests.push(["close", id]); },
      openSongInPhonePlayer(id, asset) { videoRequests.push(["phone", id, asset]); },
      pickSongVideo(id, asset) { videoRequests.push(["pick", id, asset]); },
      cancelPhonePlayer(id) { videoRequests.push(["cancel-phone", id]); }
    });
  `);
  await send("Network.setBlockedURLs", {urls: ["*.mp3", "*.mp4"]});
  const cases = [
    {id: "song-featured", asset: "qianqian", duration: 297290, count: 36, first: 17200},
    {id: "lost-song", asset: "lost-song", duration: 60210, count: 8, first: 2500}
  ];
  for (const [index, song] of cases.entries()) {
    const session = index + 1;
    const media = readFileSync(path.join(build, "android-assets", "android-video", song.asset + ".webm"));
    await run(`window.videoChunks = new Map(); window.videoReadFailure = true;
      YueNative.readSongVideo = (asset, offset) =>
      !videoReadFailure && asset === ${JSON.stringify(song.asset)} ? (videoChunks.get(offset) || "") : null`);
    for (let offset = 0; offset < media.length; offset += 262144) {
      const chunk = media.subarray(offset, offset + 262144).toString("base64");
      await run(`videoChunks.set(${offset}, ${JSON.stringify(chunk)}); true`);
    }
    await touchTap(`[data-action="song"][data-value="${song.id}"]`);
    assert.deepEqual(await run("videoRequests.at(-1)"), ["open", session, song.asset]);
    await touchTap('[data-lyrics="phone-player"]');
    assert.deepEqual(await run("videoRequests.at(-1)"), ["phone", session, song.asset]);
    assert.equal(await run(`document.querySelector('[data-lyrics="phone-player"]').disabled`), true);
    await run(`yuePhonePlayerResult(${session - 1}, "过期结果")`);
    assert.equal(await run(`document.querySelector('[data-lyrics="phone-player"]').disabled`), true);
    await run(`yuePhonePlayerResult(${session}, "")`);
    assert.equal(await run(`document.querySelector('[data-lyrics="phone-player"]').disabled`), false);
    assert.equal(await run(`
      document.querySelector(".video-song-stage").hidden
        && !document.querySelector(".video-song video").hasAttribute("src")
        && document.querySelector('.video-song-list [data-line="0"]').disabled
    `), true);
    await run(`yueSongVideoUpdate(${session - 1}, ${song.duration}, 0, "ready")`);
    assert.equal(await run(`document.querySelector('.video-song-list [data-line="0"]').disabled`), true);
    await run(`yueSongVideoUpdate(${session}, ${song.duration}, 0, "ready")`);
    assert.equal(await run(`document.querySelectorAll(".video-song-list [data-line]:enabled").length`), song.count);
    await touchTap('.video-song-list [data-line="0"]');
    assert.deepEqual(await run("videoRequests.at(-1)"), ["seek", session, song.first]);
    await run(`yueSongVideoUpdate(${session}, ${song.duration}, ${song.first + 20}, "seek")`);
    assert.equal(await run(`document.querySelector('.video-song-list [data-line="0"]').getAttribute("aria-current")`),
      "true");
    if (index === 0) await run(`yueSongVideoUpdate(${session}, 0, 0, "error", "测试系统错误")`);
    else await touchTap('[data-lyrics="compatibility"]');
    assert.equal(await run(`
      !document.querySelector(".video-song-error").hidden
        && document.querySelector(".video-song-stage").hidden
        && document.querySelector(".video-song").classList.contains("video-song-needs-file")
        && document.querySelector(".video-song-error").textContent.includes("请选择手机里对应的 MP4")
    `), true);
    await run("window.videoReadFailure = false");
    await touchTap('[data-lyrics="compatibility"]');
    assert.equal(await run(`(async () => {
      const video = document.querySelector(".video-song video");
      for (let attempt = 0; !video.readyState && !video.error && attempt < 80; attempt++) {
        await new Promise(resolve => setTimeout(resolve, 75));
      }
      if (video.error) throw new Error(video.error.message);
      return !document.querySelector(".video-song-stage").hidden
        && video.src.startsWith("blob:") && video.videoHeight === 360
        && Math.abs(video.duration - ${song.duration / 1000}) < .1;
    })()`), true);
    await touchTap('.video-song-list [data-line="0"]');
    assert.equal(await run(`(async () => {
      const video = document.querySelector(".video-song video");
      for (let attempt = 0; attempt < 40; attempt++) {
        if (!video.paused && video.currentTime > ${song.first / 1000}
          && document.querySelector('.video-song-list [data-line="0"]').classList.contains("active")) return true;
        await new Promise(resolve => setTimeout(resolve, 75));
      }
      return false;
    })()`), true);
    await touchTap('[data-lyrics="phone-player"]');
    assert.deepEqual(await run("videoRequests.at(-1)"), ["phone", session, song.asset]);
    assert.equal(await run(`document.querySelector(".video-song video").paused`), true);
    await run(`yuePhonePlayerResult(${session}, "没有可用播放器")`);
    assert.equal(await run(`document.querySelector(".video-song-error").textContent`), "没有可用播放器");
    await touchTap('[data-lyrics="pick-video"]');
    assert.deepEqual(await run("videoRequests.at(-1)"), ["pick", session, song.asset]);
    await run(`yueSongPickerResult(${session - 1}, false, "")`);
    assert.equal(await run(`document.querySelector('[data-lyrics="pick-video"]').disabled`), true);
    await run(`yueSongPickerResult(${session}, false, "")`);
    assert.equal(await run(`document.querySelector('[data-lyrics="pick-video"]').disabled`), false);
    await touchTap('[data-lyrics="pick-video"]');
    await run(`yueSongPickerResult(${session}, true, "");
      yueSongVideoUpdate(${session}, ${song.duration}, 0, "ready")`);
    assert.equal(await run(`document.querySelector(".video-song-stage").hidden
      && !document.querySelector(".video-song video").hasAttribute("src")`), true);
    await touchTap('.video-song-list [data-line="0"]');
    assert.deepEqual(await run("videoRequests.at(-1)"), ["seek", session, song.first]);
    await touchTap('[data-action="close"]');
    assert.deepEqual(await run("videoRequests.slice(-2)"), [["cancel-phone", session], ["close", session]]);
    assert.equal(await run("yueSongVideoUpdate"), null);
    assert.equal(await run("yuePhonePlayerResult"), null);
    assert.equal(await run("yueSongPickerResult"), null);
  }
}

const useControls = `
  window.click = (key, value) => {
    const button = [...document.querySelectorAll("button")].find(item => item.dataset.action === key
      && !item.disabled && (value === undefined || item.dataset.value === String(value)));
    if (!button) throw new Error("Missing enabled control: " + key + " " + value);
    button.click();
  };
  window.answer = good => {
    const q = round.questions[round.index];
    if (q.type === "build") {
      const ids = q.card.parts.map((_, i) => i);
      if (!good) ids.reverse();
      for (const id of ids) click("word", id);
    } else click("select", q.choices.findIndex(label => good === (label === q.answer)));
    click("submit");
  };
  window.playRound = good => {
    while (screen === "quiz") { answer(good); click("next"); }
  };
  window.chooseSetting = (name, value) => {
    const control = document.querySelector('[data-setting="' + name + '"]');
    if (!control) throw new Error("Missing setting: " + name);
    control.value = value;
    control.dispatchEvent(new Event("change", {bubbles: true}));
  };
`;

async function test() {
  const {targetInfos} = await send("Target.getTargets", {}, false);
  const {sessionId: attached} = await send("Target.attachToTarget", {
    targetId: targetInfos.find(target => target.type === "page").targetId, flatten: true
  }, false);
  sessionId = attached;
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Network.enable");
  await send("Network.emulateNetworkConditions", {offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1});
  await send("Network.setBlockedURLs", {urls: ["*.mp3", "*.mp4", "*.js", "*.css"]});
  await send("Page.addScriptToEvaluateOnNewDocument", {source: `
    Object.defineProperty(window, "speechSynthesis", {
      get() { throw new Error("Playback must not use system speech synthesis"); }
    });
    const originalConnect = AudioNode.prototype.connect;
    AudioNode.prototype.connect = function (destination, ...args) {
      this.testDestination = destination;
      return originalConnect.call(this, destination, ...args);
    };
    const originalStart = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...args) {
      originalStart.apply(this, args);
      window.lastPlayback = this;
    };
    const originalMediaPlay = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function (...args) {
      window.lastMedia = this;
      if (window.rejectAssetAudio) return Promise.reject(new Error("Simulated media failure"));
      return originalMediaPlay.apply(this, args);
    };
  `});
  await send("Emulation.setDeviceMetricsOverride", {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await send("Page.navigate", {url: pathToFileURL(path.join(root, "assets", "index.html")).href});
  await waitForApp();
  await run(useControls);
  assert.equal(await run(`document.querySelector('[data-setting="speechEngine"]') === null`), true);
  assert.equal(await run('document.querySelector(".mobile-head .brand strong").textContent'), "吉吉国王学粤语");
  assert.equal(await run("document.title"), "吉吉国王学粤语 · 每天开口讲粤语");
  const starterLessons = ["jyutping-start", "jyutping-initials", "jyutping-finals", "1-2", "jyutping-blend", "1-1", "1-3", "1-4", "1-5", "1-6"];
  assert.deepEqual(await run("[lessons.length, cardsById.size, nextLesson().id]"), [22, 104, starterLessons[0]]);
  const builtInClips = await run(`
    [...[...[...cardsById.values()].filter(card => !card.spelling), ...songs.flatMap(song => song.lines)].flatMap(card =>
      ["male", "female"].flatMap(voice => Object.keys(speechRates).map(speed => speechClipId(card.id, voice, speed)))),
    ...toneMnemonics.flatMap(card => Object.keys(speechRates).map(speed => speechClipId(card.id, "female", speed))),
    ...songs.flatMap(song => [song.id + "-full", ...song.lines.map(line => line.sungId)])].sort()
  `);
  assert.equal(builtInClips.length, 529);
  assert.deepEqual(readdirSync(path.join(root, "assets", "audio")).filter(name => name.endsWith(".mp3")).sort(),
    builtInClips.map(id => id + ".mp3").sort());
  const clips = [...builtInClips, ...await run("Array.from(microsoftClipIds)")].sort();
  assert.deepEqual(await run('Object.keys(JSON.parse(document.querySelector("#desktop-clips").textContent)).sort()'),
    clips);
  assert.equal(await run(`
    [...cardsById.values(), ...songs.flatMap(song => song.lines)].every(card => {
      const readings = cantoneseAnnotation(card.text, card.ping).filter(item => hanPattern.test(item.character));
      return readings.map(item => item.reading).join(" ") === card.ping
        && readings.every(item => item.candidates.includes(item.reading));
    })
  `), true);
  assert.equal(await run("document.documentElement.scrollWidth"), 390);
  await screenshot("mobile-route");
  await pointerClick('.hero [data-action="lesson"]');
  assert.equal(await run('document.querySelector("h1").textContent'), "从零学粤拼");
  const firstSample = '.jyutping-sample[data-value="ngo5"]';
  assert.ok(await playFromPointer(firstSample) > 0);
  await run('chooseSetting("voice", "female"); chooseSetting("speechRate", "slow")');
  const slowJyutping = await playFromPointer(firstSample);
  await run('chooseSetting("speechRate", "fast")');
  assert.ok(slowJyutping > 1.25 * await playFromPointer(firstSample));
  await run('chooseSetting("voice", "male"); chooseSetting("speechRate", "normal")');
  assert.equal(await run(`
    const bank = window.YueReadingBank;
    const samples = jyutpingLessons.flatMap(item => item.sections.flatMap(([, entries]) => entries.map(entry => entry[2])));
    const tokens = samples.concat(jyutpingLessons.flatMap(item => item.cards.map(card => card.ping))).join(" ").split(" ")
      .filter(token => /^[a-z]+[1-6]$/.test(token));
    tokens.every(token => {
      const index = bank.keys.indexOf(token);
      return index >= 0 && bank.voices.female.teachingSyllables.includes(token)
        && Object.values(bank.voices).every(voice => voice.offsets[index + 1] > voice.offsets[index]);
    })
  `), true);
  await screenshot("mobile-jyutping-start");
  await run('click("close"); click("lesson", "jyutping-finals")');
  await run('document.querySelectorAll(".jyutping-group")[1].open = true');
  assert.ok(await playFromPointer('.jyutping-sample[data-value="la3"]') > 0);
  assert.equal(await run("document.documentElement.scrollWidth"), 390);
  await screenshot("mobile-jyutping-finals");
  await run('click("close"); click("lesson", "jyutping-blend"); click("start")');
  assert.equal(await run('document.querySelector("h1").textContent'), "听一听，选出对应的粤拼");
  await run('progress.voice = "female"');
  assert.ok(await playFromPointer('.prompt [data-action="audio"]') > 0);
  await run('answer(false)');
  assert.ok(await playFromPointer('.feedback [data-action="audio"]') > 0);
  await run('progress.voice = "male"');
  await run('click("next"); click("close"); click("exit"); click("page", "review"); click("review"); playRound(true); click("close"); click("page", "route")');
  assert.equal(await run("mistakeCards().length"), 0);
  const allLessons = Array.from({length: 3}, (_, stage) => Array.from({length: 6}, (_, index) => `${stage + 1}-${index + 1}`));
  allLessons[0] = starterLessons;
  assert.deepEqual(await run(`
    [0, 1, 2].map(stage => {
      click("stage", stage);
      return [...document.querySelectorAll(".lesson-row:not(:disabled)")].map(row => row.dataset.value);
    })
  `), allLessons);
  assert.equal(await run(`click("lesson", "3-4"); document.querySelector("h1").textContent`), "委婉与协商");
  await run(`click("close")`);
  assert.deepEqual(await run(`
    click("page", "free");
    [...document.querySelectorAll(".lesson-row:not(:disabled)")].map(row => row.dataset.value)
  `), allLessons.flat());
  assert.equal(await run(`click("lesson", "3-5"); document.querySelector("h1").textContent`), "讲一个故事");
  await run(`click("close"); click("page", "route"); click("stage", 0)`);
  assert.equal(await run(`click("lesson", "1-1"); screen`), "study");
  await screenshot("mobile-study");
  const cardSpeaker = '[data-action="audio"][data-value="1-1-5"]';
  assert.ok(await playFromPointer(cardSpeaker) > 0);
  await run(`click("open-voices")`);
  assert.equal(await run('document.querySelector("h1").textContent'), "粤语声音库");
  assert.ok(await playFromPointer('[data-action="voice-preview"][data-value="female"]') > 0);
  assert.equal(await run("progress.voice"), "male");
  await run(`click("voice-select", "female")`);
  assert.equal(await run(`document.querySelector('[data-action="voice-select"][data-value="female"]').getAttribute("aria-pressed")`), "true");
  assert.ok(await playFromPointer('[data-action="voice-check"][data-value="1"]') > 0);
  assert.equal(await run(`click("close"); screen`), "study");
  await run(`chooseSetting("voice", "female"); chooseSetting("speechRate", "slow")`);
  const slowDuration = await playFromPointer(cardSpeaker);
  await run(`chooseSetting("speechRate", "fast")`);
  const fastDuration = await playFromPointer(cardSpeaker);
  assert.ok(fastDuration > 0 && slowDuration > fastDuration * 1.2);
  await run(`click("close"); click("page", "songs"); click("song", "song-1")`);
  assert.equal(await run(`document.querySelectorAll(".lyric-row").length`), 4);
  await screenshot("mobile-song");
  assert.ok(await playFromPointer('[data-value="song-1-full"]') > 12);
  const lineDuration = await playFromPointer('[data-value="song-1-line-1"]');
  assert.ok(lineDuration > 1 && lineDuration < 6);
  assert.ok(await playFromPointer('[data-value="song-1-read-1"]') > 0);
  await run(`click("stop-audio"); click("close"); click("song", "song-2")`);
  assert.equal(await run(`document.querySelector("h1").textContent`), "雨後一齊行");
  assert.ok(await playFromPointer('[data-value="song-2-full"]') > 12);
  await run(`click("close")`);
  await testLostSong(pointerClick, true);
  await testQianqian(pointerClick, true);
  await run(`
    click("page", "language");
    window.doLanguage = (mode, input) => {
      const selector = document.querySelector("#language-mode");
      selector.value = mode;
      selector.dispatchEvent(new Event("change", {bubbles: true}));
      document.querySelector("#language-input").value = input;
      document.querySelector("#language-form").requestSubmit();
    };
    doLanguage("annotate", "我會開會。😀𰻞<img src=x>");
  `);
  assert.deepEqual(await run(`[...document.querySelectorAll("#language-result ruby rt")].map(rt => rt.textContent)`),
    ["ngo5", "wui5", "hoi1", "wui2", "?"]);
  assert.equal(await run(`document.querySelector("#language-form").textContent.includes("启动本机粤语合成.cmd")`), true);
  assert.deepEqual(await run(`
    const engine = document.querySelector('[data-setting="speechEngine"]');
    [engine.value, engine.querySelector('[value="sovits"]').disabled]
  `), ["builtin", true]);
  assert.equal(await run(`document.querySelector("#language-result").textContent.includes("。😀") && !document.querySelector("#language-result img")`), true);
  assert.equal(await run(`
    doLanguage("toYue", "你好，明天我想去买东西。");
    document.querySelector("#language-result .language-text").textContent
  `), "你好，聽日我想去買嘢。");
  const resultReader = '#language-result [data-action="language-read"]';
  await run(`chooseSetting("voice", "male"); chooseSetting("speechRate", "normal")`);
  const normalReading = await playFromPointer(resultReader);
  assert.ok(normalReading > 1);
  assert.equal(await run("lastPlayback.buffer.sampleRate"), 12000);
  await run(`chooseSetting("voice", "female"); chooseSetting("speechRate", "slow")`);
  const slowReading = await playFromPointer(resultReader);
  await run(`chooseSetting("speechRate", "fast")`);
  const fastReading = await playFromPointer(resultReader);
  assert.ok(fastReading > 1 && slowReading > fastReading * 1.5);
  await run(`doLanguage("annotate", "你今晚得唔得閒？")`);
  assert.ok(await playFromPointer(resultReader) > 0);
  assert.equal(await run("lastPlayback.buffer.sampleRate"), 16000);
  await run(`doLanguage("toYue", "你好，明天我想去买东西。")`);
  await screenshot("mobile-language");
  await run(`
    const field = document.querySelector("#language-input");
    field.value = "你吃饭了吗？";
    field.dispatchEvent(new Event("input", {bubbles: true}));
  `);
  assert.ok(await playFromPointer('#language-form [data-action="language-read"]') > 0);
  assert.equal(await run(`document.querySelector("#language-result .language-text").textContent`), "你食咗飯未？");
  assert.equal(await run(`
    doLanguage("toMandarin", "你喺邊度？我仲未食飯。");
    document.querySelector("#language-result .language-text").textContent
  `), "你在哪里？我还没吃饭。");
  assert.match(await run(`document.querySelector('#language-result [data-action="language-read"]').textContent`), /朗读粤语原文/);
  assert.ok(await playFromPointer(resultReader) > 1);
  await run(`doLanguage("annotate", "你好呀，今晚去邊度？")`);
  assert.ok(await playFromPointer(resultReader) > 1);
  await run(`doLanguage("annotate", "𰻞")`);
  await pointerClick(resultReader);
  assert.match(await run(`document.querySelector("#toast").textContent`), /没有可朗读/);
  assert.equal(await run(`
    doLanguage("toYue", "量子纠缠。");
    document.querySelector("#language-result mark").textContent
  `), "量子糾纏");
  await run(`click("page", "route"); click("lesson", "1-1")`);
  assert.equal(await run(`click("start"); click("close"); click("cancel-exit"); screen`), "quiz");
  assert.equal(await run(`playRound(false); result.passed`), false);
  assert.deepEqual(await run("[mistakeCards().length, nextLesson().id, result.xp]"), [3, "jyutping-start", 0]);
  await run(`click("page", "review"); click("review"); playRound(true)`);
  assert.deepEqual(await run("[mistakeCards().length, result.correct, result.xp]"), [0, 3, 3]);
  await run(`
    click("page", "review");
    click("page", "route");
    for (const lesson of lessons) {
      click("stage", lesson.stageIndex);
      click("lesson", lesson.id); click("start");
      if (lesson.challenge && (round.questions.length !== 8 || round.hearts !== null)) throw new Error("Invalid free challenge");
      playRound(true);
      if (!result.passed) throw new Error("Unexpected failure " + lesson.id);
      if (lesson.id === "1-5" && nextLesson().id !== "2-1") throw new Error("Incorrect next lesson recommendation");
      if (document.querySelector(".result").textContent.includes("解锁")) throw new Error("Outdated unlock message");
      click("close");
    }
  `);
  assert.deepEqual(await run("[Object.keys(progress.passed).length, progress.days[localDay()], streak()]"), [22, 474, 1]);
  await run(`click("page", "progress")`);
  await screenshot("mobile-progress");
  await run(`
    const legacy = {...progress};
    delete legacy.startStage;
    delete legacy.difficulty;
    delete legacy.voice;
    delete legacy.speechRate;
    localStorage.setItem(storageKey, JSON.stringify(legacy));
  `);
  await run("window.reloading = true");
  await send("Page.reload");
  await waitForApp();
  await run(useControls);
  assert.deepEqual(await run("[Object.keys(progress.passed).length, progress.days[localDay()], nextLesson() === undefined, progress.difficulty, progress.startStage, progress.voice, progress.speechRate]"),
    [22, 474, true, "standard", 0, "male", "normal"]);
  await run(`localStorage.removeItem(storageKey)`);
  await send("Emulation.setDeviceMetricsOverride", {width: 1280, height: 900, deviceScaleFactor: 1, mobile: false});
  await run("window.reloading = true");
  await send("Page.reload");
  await waitForApp();
  await screenshot("desktop-route");
  await run(useControls);
  await run(`click("page", "songs"); click("song", "lost-song")`);
  assert.equal(await run(`
    !document.querySelector(".video-song-overlay").hidden && document.querySelector(".video-song-below").hidden
  `), true);
  await pointerClick('.video-song-overlay [data-line="0"]');
  await screenshot("desktop-lost-song");
  await run(`click("close"); click("page", "route")`);
  assert.deepEqual(await run(`
    chooseSetting("startStage", 2);
    chooseSetting("difficulty", "hard");
    chooseSetting("voice", "female");
    chooseSetting("speechRate", "slow");
    [nextLesson().id, Object.keys(progress.passed).length]
  `), ["3-1", 0]);
  await run("window.reloading = true");
  await send("Page.reload");
  await waitForApp();
  await run(useControls);
  assert.deepEqual(await run(`
    click("lesson", "3-1"); click("start");
    [progress.startStage, progress.difficulty, round.hearts, round.mode.score, progress.voice, progress.speechRate]
  `), [2, "hard", 2, 85, "female", "slow"]);
  assert.deepEqual(await run(`playRound(false); [round.index + 1, result.passed]`), [2, false]);
  assert.deepEqual(await run(`
    click("close"); click("page", "free"); click("lesson", "3-6"); click("start");
    playRound(false);
    [round.index + 1, round.hearts, result.passed, nextLesson().id]
  `), [8, null, false, "3-1"]);
  assert.deepEqual(await run(`
    click("close"); click("lesson", "3-4"); click("start"); playRound(false);
    [round.index + 1, round.hearts, result.passed, nextLesson().id]
  `), [5, null, false, "3-1"]);
  assert.equal(await run(`click("start"); screen`), "quiz");
  await run(`click("close"); click("exit"); click("page", "route"); chooseSetting("startStage", 0); chooseSetting("difficulty", "easy")`);
  assert.deepEqual(await run(`
    click("lesson", "1-1"); click("start");
    const firstChoiceCount = round.questions.find(q => q.choices).choices.length;
    for (const good of [false, false, true, true, true]) { answer(good); click("next"); }
    [firstChoiceCount, round.hearts, result.passed, result.correct, nextLesson().id]
  `), [3, null, true, 3, "jyutping-start"]);
  await run(`click("close"); click("page", "route"); click("lesson", "1-2")`);
  assert.deepEqual(await run(`
    [document.querySelector("h1").textContent,
      [...document.querySelectorAll(".tone-study")].map(section => section.querySelectorAll('[data-action="tone-read"]').length)]
  `), ["认识九声六调", [0, 3, 5]]);
  assert.equal(await run('document.querySelectorAll("[data-action=tone-recording]").length'), 36);
  await run(`chooseSetting("voice", "female"); chooseSetting("speechRate", "normal")`);
  assert.equal(await run("YueReadingBank.voices.female.preset"), "soft-v2");
  for (let tone = 1; tone <= 6; tone++) {
    assert.ok(await playFromPointer(`[data-action="audio"][data-value="1-2-${tone}"]`) > 0);
  }
  for (const [group, count] of [["entering", 3], ["mnemonics", 5]]) {
    for (let index = 0; index < count; index++) {
      assert.ok(await playFromPointer(`[data-value="${group}:${index}"]`) > 0);
    }
  }
  const mnemonic = '[data-value="mnemonics:4"]';
  assert.ok(await playFromPointer(mnemonic) > 1);
  assert.deepEqual(await run(`[playingClip, lastPlayback.buffer.sampleRate, toneMnemonics[4].ping]`),
    ["tone-mnemonic-5-female-normal", 16000, "ni1 wun2 zeng3 ngau4 naam5 min6"]);
  await run(`chooseSetting("speechRate", "slow")`);
  const slowMnemonic = await playFromPointer(mnemonic);
  await run(`chooseSetting("speechRate", "fast")`);
  assert.ok(slowMnemonic > 1.25 * await playFromPointer(mnemonic));
  await run(`chooseSetting("speechRate", "normal")`);
  const tonePhrase = '[data-value="tone-recording-p-menu"]';
  const toneExample = '[data-value="tone-recording-m1"]';
  await run(`chooseSetting("voice", "msMale")`);
  assert.ok(await playFromPointer(tonePhrase) > 2);
  assert.equal(await run("playingClip"), "tone-recording-p-menu-ms-male-normal");
  await run(`chooseSetting("voice", "msFemale"); chooseSetting("speechRate", "slow")`);
  const slowTone = await playFromPointer(toneExample);
  assert.equal(await run("playingClip"), "tone-recording-m1-ms-female-slow");
  await run(`chooseSetting("speechRate", "fast")`);
  assert.ok(slowTone > 1.4 * await playFromPointer(toneExample));
  await run(`click("close"); click("lesson", "1-1"); chooseSetting("speechRate", "normal")`);
  assert.ok(await playFromPointer(cardSpeaker) > 0);
  assert.equal(await run("playingClip"), "1-1-5-ms-female-normal");
  await run(`click("close"); click("lesson", "jyutping-start"); chooseSetting("voice", "msMale")`);
  assert.ok(await playFromPointer(firstSample) > 0);
  assert.equal(await run("playingClip"), "jp-ngo5-ms-male-normal");
  await run(`click("close"); click("page", "songs"); click("song", "song-1")`);
  assert.ok(await playFromPointer('[data-action="audio"][data-value="song-1-read-1"]') > 0);
  assert.equal(await run("playingClip"), "song-1-read-1-ms-male-normal");
  await run(`click("close"); click("page", "route"); click("lesson", "1-2")`);
  await run(`chooseSetting("voice", "female"); chooseSetting("speechRate", "normal")`);
  await screenshot("desktop-tone-guide");

  if (testLocal) {
    await send("Network.emulateNetworkConditions", {offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1});
    const token = readFileSync(path.join(build, "sovits", "session.txt"), "ascii").trim();
    const entry = pathToFileURL(path.join(root, "assets", "index.html")).href;
    await send("Page.navigate", {url: "about:blank"});
    await send("Page.navigate", {url: entry + "#sovits=" + token});
    await waitForApp();
    await run(useControls);
    assert.equal(await run("nextLesson().id"), "1-2");
    assert.equal(await run("location.hash"), "");
    assert.equal(await run("YueLocalSpeech.health().then(info => info.ready && info.protocol === 6)"), true);
    assert.equal(await run(`
      click("open-voices"); click("voice-local-reference");
      document.querySelector(".local-voice").open
    `), true);
    assert.equal(await run(`
      click("open-voices"); click("voice-local-check");
      document.querySelector("#language-input").value.includes("真係㗎？") && progress.speechEngine === "sovits"
    `), true);
    await run(`
      click("page", "language");
      window.readingText = "架車幾時到？真係㗎？號碼係" + Date.now() + "。";
      chooseSetting("speechEngine", "sovits");
      chooseSetting("voice", "female");
      chooseSetting("speechRate", "fast");
      const input = document.querySelector("#language-input");
      input.value = readingText;
      input.dispatchEvent(new Event("input", {bubbles: true}));
      window.lastPlayback = null;
    `);
    assert.equal(await run(`document.querySelector('[data-setting="speechEngine"] [value="sovits"]').disabled`), false);
    await pointerClick('#language-form [data-action="language-read"]');
    assert.equal(await run(`
      (async () => {
        for (let attempt = 0; attempt < 1500; attempt++) {
          if (window.lastPlayback) return document.querySelector("#local-download").hidden;
          await new Promise(resolve => setTimeout(resolve, 75));
        }
        throw new Error(document.querySelector("#toast").textContent);
      })()
    `), true);
    assert.equal(await run(`
      (async () => {
        const link = document.querySelector("#local-download");
        for (let attempt = 0; link.hidden && attempt < 1100; attempt++) {
          await new Promise(resolve => setTimeout(resolve, 75));
        }
        if (link.hidden) return false;
        const wav = new Uint8Array(await fetch(link.href).then(response => response.arrayBuffer()));
        const repeat = await YueLocalSpeech.speech(readingText, "female", 1.25, undefined, () => {
          throw new Error("Repeated reading should come from the cache");
        });
        const cached = new Uint8Array(await repeat.wav.arrayBuffer());
        const header = new DataView(wav.buffer);
        return !repeat.streamed && header.getUint32(0) === 0x52494646 && header.getUint32(8) === 0x57415645
          && cached.length === wav.length && cached.every((byte, i) => byte === wav[i]);
      })()
    `), true);
    await run(`click("page", "route"); click("lesson", "1-1");`);
    assert.ok(await playFromPointer(cardSpeaker) > 0);
    assert.equal(await run("lastPlayback.buffer.sampleRate"), 16000);
    console.log("PASS: streamed playback before WAV export, exact cached replay, fixed offline lesson playback, and previous progress.");
  }

  const nativeScript = await send("Page.addScriptToEvaluateOnNewDocument", {source: `
    window.lastClip = "";
    window.YueNative = {
      appVersion: () => "1.0.33",
      readProgress: () => "{}",
      saveProgress: () => true,
      stopAudio: () => {},
      playAudio: id => { window.lastClip = id; }
    };
  `});
  await send("Emulation.setDeviceMetricsOverride", {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await run("window.reloading = true");
  if (testAndroidAssets) {
    await send("Network.setBlockedURLs", {urls: ["*.mp3"]});
    await send("Page.navigate", {url: pathToFileURL(path.join(build, "android-assets", "index.html")).href});
  } else {
    await send("Page.reload");
  }
  await waitForApp();
  await run(useControls);
  assert.equal(await run(`document.querySelector('[data-setting="speechEngine"]') === null`), true);
  assert.equal(await run(`
    click("lesson", "1-1"); chooseSetting("voice", "female"); chooseSetting("speechRate", "slow"); click("start");
    while (round.questions[round.index].type !== "listen") { answer(true); click("next"); }
    document.querySelector("h1").textContent
  `), "听发音，选出普通话意思");
  await screenshot("mobile-quiz");
  assert.equal(await run(`click("audio"); lastClip === round.questions[round.index].card.id + "-female-slow"`), true);
  assert.deepEqual(await run(`(async () => {
    window.rejectAssetAudio = true;
    window.lastPlayback = null;
    window.yueAudioFailed(lastClip);
    await Promise.resolve();
    return [!!lastMedia, lastPlayback?.buffer.sampleRate, document.querySelector("h1").textContent];
  })()`), [true, 12000, "听发音，选出普通话意思"]);
  assert.equal(await run(`(async () => {
    const createBuffer = AudioContext.prototype.createBuffer;
    try {
      AudioContext.prototype.createBuffer = () => { throw new Error("Simulated Web Audio failure"); };
      window.yueAudioFailed(lastClip);
      await Promise.resolve();
      return document.querySelector("h1").textContent;
    } finally {
      AudioContext.prototype.createBuffer = createBuffer;
    }
  })()`), "选出这句粤语的意思");
  assert.equal(await run(`document.querySelector(".prompt").textContent.includes(round.questions[round.index].card.text)`), true);
  await run(`playRound(true)`);
  assert.equal(await run("result.passed"), true);
  await run(`
    click("close"); click("page", "language");
    const field = document.querySelector("#language-input");
    field.value = "你好，我哋一齊去飲茶。";
    field.dispatchEvent(new Event("input", {bubbles: true}));
  `);
  assert.equal(await run('cantoneseAnnotation("請問架車幾時到？").slice(-4, -1).map(item => item.reading).join(" ")'), "gei2 si4 dou3");
  assert.ok(await playFromPointer('#language-form [data-action="language-read"]') > 1);
  assert.deepEqual(await run(`
    const filter = lastPlayback.testDestination;
    const equalizer = filter.testDestination;
    [filter.type, filter.frequency.value, equalizer.type, equalizer.frequency.value, equalizer.gain.value]
  `), ["highpass", 65, "peaking", 4600, -3.5]);
  assert.deepEqual(await run(`(() => {
    let reading;
    YueNative.testAudio = () => { window.testToneRequested = true; };
    YueNative.playReading = (id, samples) => { reading = {id, samples}; return true; };
    render();
    click("test-audio");
    window.lastPlayback = null;
    click("language-read");
    const slow = reading;
    chooseSetting("speechRate", "fast");
    click("language-read");
    const fast = reading;
    yueReadingEnded(slow.id, false);
    const staleIgnored = lastPlayback === null;
    const raw = Uint8Array.from(atob(fast.samples), character => character.charCodeAt(0));
    const pcm = new DataView(raw.buffer);
    let peak = 0;
    for (let i = 0; i < raw.length; i += 2) peak = Math.max(peak, Math.abs(pcm.getInt16(i, true)));
    yueReadingEnded(fast.id, false);
    return [testToneRequested, staleIgnored, slow.samples.length > fast.samples.length, peak > 1000,
      raw.length > 24000 * 2, lastPlayback?.buffer.sampleRate];
  })()`), [true, true, true, true, true, 12000]);
  if (testAndroidAssets) {
    assert.deepEqual(readdirSync(path.join(build, "android-assets", "pcm")).sort(), clips.map(id => id + ".ulaw").sort());
    assert.deepEqual(readdirSync(path.join(build, "android-assets", "audio")).sort(), clips.map(id => id + ".mp3").sort());
    await send("Emulation.setTouchEmulationEnabled", {enabled: true});
    await run(`
      delete progress.passed["1-1"];
      click("page", "route");
      window.previousClosest = Element.prototype.closest;
      Element.prototype.closest = function (selector) {
        if (selector === "button[data-action]") throw new Error("Simulated unsupported click delegation");
        return previousClosest.call(this, selector);
      };
      window.previousDictionary = window.ToJyutping;
      window.ToJyutping = undefined;
    `);
    await touchTap('.hero [data-action="lesson"]');
    assert.equal(await run('document.querySelector("h1").textContent'), "从零学粤拼");
    await run(`
      window.jyutpingPcm = "";
      chooseSetting("voice", "female");
      YueNative.playReading = (id, samples) => { window.jyutpingPcm = samples; return true; };
    `);
    await touchTap(firstSample);
    assert.ok(await run('jyutpingPcm.length') > 8000);
    await touchTap('[data-action="close"]');
    await touchTap('.lesson-row[data-value="1-1"]');
    assert.equal(await run('document.querySelector("h1").textContent'), "初次见面");
    assert.ok(await run('document.querySelectorAll(".study-card rt").length > 0'));
    await touchTap('[data-action="open-voices"]');
    await touchTap('[data-action="voice-preview"][data-value="male"]');
    assert.equal(await run('lastClip === speechClipId(voiceComparison.id, "male")'), true);
    await touchTap('[data-action="voice-select"][data-value="male"]');
    assert.equal(await run('progress.voice'), 'male');
    await touchTap('[data-action="close"]');
    await touchTap(cardSpeaker);
    assert.equal(await run(`lastClip === speechClipId(document.querySelector(${JSON.stringify(cardSpeaker)}).dataset.value)`), true);
    await run('notify("这段音频暂时无法播放，已显示原句和粤拼。", 0)');
    await touchTap('[data-action="start"]');
    assert.equal(await run('screen'), "quiz");
    await run(`
      toast.hidden = true;
      window.ToJyutping = previousDictionary;
      click("close"); click("exit"); click("page", "language");
      const readingField = document.querySelector("#language-input");
      readingField.value = "聽日見！";
      readingField.dispatchEvent(new Event("input", {bubbles: true}));
      window.tappedReading = null;
      YueNative.playReading = (id, samples) => { window.tappedReading = {id, samples}; return true; };
    `);
    await touchTap('#language-form [data-action="language-read"]');
    assert.equal(await run('tappedReading.samples.length > 10000 && !document.querySelector("#language-result").hidden'), true);
    const firstReading = await run("tappedReading.id");
    await touchTap('#language-result [data-action="language-read"]');
    assert.equal(await run("tappedReading.id"), firstReading + 1);
    await run(`click("page", "route"); click("lesson", "1-2"); chooseSetting("voice", "male")`);
    for (const speed of ["slow", "normal", "fast"]) {
      await run(`chooseSetting("speechRate", "${speed}")`);
      await touchTap('[data-value="mnemonics:4:female"]');
      assert.equal(await run("lastClip"), `tone-mnemonic-5-female-${speed}`);
    }
    await touchTap('[data-value="mnemonics:4:male"]');
    assert.deepEqual(await run("[tappedReading.id, progress.voice]"), [firstReading + 2, "male"]);
    await run(`click("close")`);
    await run("window.rejectAssetAudio = false");
    await testLostSong(touchTap, false);
    await testQianqian(touchTap, false);
    await testNativeSongVideo();
    await run(`click("page", "progress")`);
    assert.match(await run(`document.querySelector(".about").textContent`), /App 版本 1\.0\.33/);
    await run(`
      click("page", "route");
      chooseSetting("speechRate", "normal");
      click("open-voices");
      window.cloudCalls = 0;
      window.fetch = () => { cloudCalls++; throw new Error("Offline playback must not fetch"); };
    `);
    await run(`click("voice-select", "msMale"); click("close"); click("lesson", "1-2"); chooseSetting("speechRate", "slow")`);
    await touchTap(tonePhrase);
    assert.equal(await run("lastClip"), "tone-recording-p-menu-ms-male-slow");
    await run(`chooseSetting("voice", "msFemale"); chooseSetting("speechRate", "fast")`);
    await touchTap(toneExample);
    assert.deepEqual(await run("[lastClip, cloudCalls]"), ["tone-recording-m1-ms-female-fast", 0]);
    await send("Emulation.setTouchEmulationEnabled", {enabled: false});
    console.log("PASS: touch input opens courses without the dictionary, starts exercises, and sends text reading to the native bridge.");
    await send("Page.removeScriptToEvaluateOnNewDocument", {identifier: nativeScript.identifier});
    await send("Network.setBlockedURLs", {urls: []});
    await run("window.reloading = true");
    await send("Page.navigate", {url: pathToFileURL(path.join(build, "android-assets", "index.html")).href});
    await waitForApp();
    await run(useControls);
    assert.equal(await run("audioPlayer === assetAudio"), true);
    await run(`click("lesson", "1-1")`);
    await pointerClick(cardSpeaker);
    assert.equal(await run(`(async () => {
      for (let attempt = 0; attempt < 40; attempt++) {
        if (window.lastMedia?.currentTime > 0) return true;
        await new Promise(resolve => setTimeout(resolve, 75));
      }
      return false;
    })()`), true);
    assert.equal(await run(`click("close"); click("page", "free"); document.querySelector("h1").textContent`), "自由练习");
    console.log("PASS: unbundled Android page navigates and plays an installed audio asset with no native bridge.");
  }
  assert.deepEqual(errors, []);
  console.log("PASS: offline Jyutping lessons and quizzes, voice/tempo switching, translation, native-bridge mode, songs, 22 levels and legacy progress.");
}

const timer = setTimeout(() => {
  console.error("Timed out waiting for Chrome");
  browser.kill();
  process.exitCode = 1;
}, testLocal ? 240000 : 60000);
test().catch(error => { console.error(error); process.exitCode = 1; })
  .finally(() => { clearTimeout(timer); browser.kill(); });
