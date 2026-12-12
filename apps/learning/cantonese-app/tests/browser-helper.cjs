"use strict";
const {spawn} = require("node:child_process");
const {mkdirSync, mkdtempSync, writeFileSync} = require("node:fs");
const path = require("node:path");

module.exports = async function browserCheck(output) {
  mkdirSync(output, {recursive: true});
  const browser = spawn("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", [
    "--headless", "--no-first-run", "--disable-background-networking", "--disable-gpu", "--mute-audio",
    "--autoplay-policy=no-user-gesture-required", "--remote-debugging-pipe",
    "--user-data-dir=" + mkdtempSync(path.join(output, "microsoft-ui-")), "about:blank"
  ], {stdio: ["ignore", "ignore", "inherit", "pipe", "pipe"], windowsHide: true});
  const jobs = new Map(), errors = [];
  let next = 0, pending = "", session;
  browser.stdio[4].setEncoding("utf8");
  browser.stdio[4].on("data", chunk => {
    pending += chunk;
    let index;
    while ((index = pending.indexOf("\0")) >= 0) {
      const message = JSON.parse(pending.slice(0, index));
      pending = pending.slice(index + 1);
      if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails);
      const job = jobs.get(message.id);
      if (!job) continue;
      jobs.delete(message.id);
      if (message.error) job.reject(new Error(JSON.stringify(message.error)));
      else job.resolve(message.result);
    }
  });
  browser.on("exit", code => { for (const job of jobs.values()) job.reject(new Error("Chrome exited " + code)); jobs.clear(); });
  function send(method, params = {}, bound = true) {
    return new Promise((resolve, reject) => {
      const id = ++next;
      jobs.set(id, {resolve, reject});
      browser.stdio[3].write(JSON.stringify({id, method, params, sessionId: bound ? session : undefined}) + "\0");
    });
  }
  async function run(expression) {
    const result = await send("Runtime.evaluate", {expression, awaitPromise: true, returnByValue: true});
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return result.result.value;
  }
  async function wait(expression, timeout = 20000) {
    const end = Date.now() + timeout;
    while (Date.now() < end) {
      if (await run(expression).catch(() => false)) return;
      await new Promise(resolve => setTimeout(resolve, 150));
    }
    throw new Error("Timed out: " + expression);
  }
  const targets = await send("Target.getTargets", {}, false);
  session = (await send("Target.attachToTarget", {targetId: targets.targetInfos.find(t => t.type === "page").targetId, flatten: true}, false)).sessionId;
  await send("Runtime.enable");
  await send("Page.enable");
  return {send, run, wait, errors,
    async screenshot(name) { const {data} = await send("Page.captureScreenshot"); writeFileSync(path.join(output, name + ".png"), Buffer.from(data, "base64")); },
    close() { browser.kill(); }
  };
};
