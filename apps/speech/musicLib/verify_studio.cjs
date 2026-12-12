"use strict";

const assert = require("node:assert/strict");
const {spawn} = require("node:child_process");
const {mkdtempSync, mkdirSync, writeFileSync} = require("node:fs");
const path = require("node:path");

const runtime = path.join(__dirname, "runtime");
mkdirSync(runtime, {recursive: true});
const browser = spawn("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", [
  "--headless", "--no-first-run", "--disable-background-networking", "--disable-gpu", "--mute-audio",
  "--remote-debugging-pipe", "--user-data-dir=" + mkdtempSync(path.join(runtime, "ui-check-")), "about:blank"
], {stdio: ["ignore", "ignore", "inherit", "pipe", "pipe"], windowsHide: true});
const pending = new Map();
const errors = [];
let nextId = 0, buffer = "", session;
browser.stdio[4].setEncoding("utf8");
browser.stdio[4].on("data", chunk => {
  buffer += chunk;
  let end;
  while ((end = buffer.indexOf("\0")) >= 0) {
    const message = JSON.parse(buffer.slice(0, end));
    buffer = buffer.slice(end + 1);
    if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
    const job = pending.get(message.id);
    if (!job) continue;
    pending.delete(message.id);
    if (message.error) job.reject(new Error(JSON.stringify(message.error)));
    else job.resolve(message.result);
  }
});
browser.on("exit", code => {
  for (const job of pending.values()) job.reject(new Error("Browser exited " + code));
  pending.clear();
});
function send(method, params = {}, bound = true) {
  return new Promise((resolve, reject) => {
    const id = ++nextId;
    pending.set(id, {resolve, reject});
    browser.stdio[3].write(JSON.stringify({id, method, params, sessionId: bound ? session : undefined}) + "\0");
  });
}
async function run(expression) {
  const result = await send("Runtime.evaluate", {expression, awaitPromise: true, returnByValue: true});
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception.description);
  return result.result.value;
}
async function wait(expression) {
  for (let i = 0; i < 100; i++) {
    if (await run(expression).catch(() => false)) return;
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  throw new Error("Timed out: " + expression);
}
async function clickText(text) {
  await run(`(() => {
    const button = [...document.querySelectorAll("button")].find(b => b.textContent.trim() === ${JSON.stringify(text)} && b.offsetParent !== null);
    if (!button) throw new Error("Button missing: " + ${JSON.stringify(text)});
    button.click();
  })()`);
}
async function screenshot(name) {
  await new Promise(resolve => setTimeout(resolve, 800));
  const {data} = await send("Page.captureScreenshot");
  writeFileSync(path.join(runtime, name + ".png"), Buffer.from(data, "base64"));
}
async function main() {
  const {targetInfos} = await send("Target.getTargets", {}, false);
  session = (await send("Target.attachToTarget", {targetId: targetInfos.find(t => t.type === "page").targetId, flatten: true}, false)).sessionId;
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {width: 1366, height: 1000, deviceScaleFactor: 1, mobile: false});
  await send("Page.navigate", {url: process.argv[2] || "http://127.0.0.1:7861/"});
  await wait('document.querySelector("#script textarea") && document.querySelector("#speaker-info").textContent.includes("草稿")');
  await screenshot("studio-compose");
  assert.equal(await run('document.documentElement.scrollWidth > innerWidth'), false);
  await run(`(() => {
    const input = document.querySelector('#script textarea');
    input.value = '子宫癸水在其中，丑癸辛金己土同；加速度係-2.5。';
    input.dispatchEvent(new Event('input', {bubbles:true}));
  })()`);
  await clickText("预览文本和术语");
  await wait('document.querySelector("#reading-preview ruby") && document.querySelector("#script textarea").value.includes("负二点五")');
  assert.equal(await run('document.querySelector("#script textarea").value'), '子宫癸水在其中，丑癸辛金己土同；加速度係负二点五。');
  assert.equal(await run('document.querySelector("#reading-preview").textContent.includes("cau2")'), true);
  assert.equal(await run('document.querySelector("#reading-preview").textContent.includes("醜")'), false);
  await screenshot("studio-preview");
  await clickText("＋ 创建声音");
  await wait('document.querySelector("#create-card").offsetParent !== null');
  await screenshot("studio-create");
  assert.ok(await run('document.querySelector("#create-card").textContent.includes("录音对应的文字")'));
  await clickText("返回声音库");
  await wait('document.querySelector("#voice-library").offsetParent !== null');
  await screenshot("studio-library");
  assert.ok(await run('document.querySelector("#voice-library").textContent.includes("yue_nv_001")'));
  await clickText("使用此声音");
  await wait('document.querySelector("#script").offsetParent !== null');
  await clickText("生成历史");
  await screenshot("studio-history");
  assert.equal(await run('document.documentElement.scrollWidth > innerWidth'), false);
  await send("Emulation.setDeviceMetricsOverride", {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
  await clickText("生成设置");
  await screenshot("studio-mobile");
  assert.equal(await run('document.documentElement.scrollWidth > innerWidth'), false);
  assert.deepEqual(errors, []);
  console.log("PASS: script-preserving preview, aligned Jyutping, composer, voice selection, history, responsive layout, and no browser exceptions.");
}
main().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => {
  send("Browser.close", {}, false).catch(() => browser.kill());
});
