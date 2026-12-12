"use strict";
const assert = require("node:assert/strict");
const {readFileSync, writeFileSync} = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const launch = require("./browser-helper.cjs");
const root = path.resolve(__dirname, "..");

async function main() {
  const b = await launch(path.join(root, "build"));
  const {run, send, wait} = b;
  const session = JSON.parse(readFileSync(path.join(root, "../musicLib/runtime/microsoft-session.json"), "utf8"));
  try {
    await send("Page.addScriptToEvaluateOnNewDocument", {source: `
      const start=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(...args){window.lastAudio=this;return start.apply(this,args);};
    `});
    await send("Emulation.setDeviceMetricsOverride", {width:390,height:844,deviceScaleFactor:1,mobile:true});
    await send("Page.navigate", {url:pathToFileURL(path.join(root,"assets/index.html")).href + "#microsoft=" + session.token});
    await wait('!!document.querySelector("[data-action=lesson]")');
    await run(`window.choose=(key,value)=>{const node=document.querySelector('[data-setting="'+key+'"]');node.value=value;node.dispatchEvent(new Event('change',{bubbles:true}));};showPage("language");choose("speechEngine","microsoft");`);
    assert.equal(await run('progress.voice'),"msMale");
    assert.equal(await run('document.documentElement.scrollWidth>innerWidth'),false);
    // A known course sentence must never call the online provider.
    await run(`window.originalOnline=microsoftSpeech.speech;window.onlineCalls=0;microsoftSpeech.speech=(...args)=>{onlineCalls++;return originalOnline(...args);};languageInput=voiceComparison.text;render();processLanguage();playLanguageReading();`);
    assert.equal(await run('onlineCalls'),0);
    await run(`choose("voice","msFemale");languageMode="annotate";languageInput="你好，我哋一齊學廣東話。";render();processLanguage();playLanguageReading();`);
    await wait('!!localDownload && !microsoftSpeechJob',30000);
    assert.equal(await run('lastAudio.buffer.duration>0'),true);
    assert.equal(await run('document.querySelector("#local-download").download'),"粤语朗读.mp3");
    await b.screenshot("microsoft-desktop-mobile-layout");
    // Deny outgoing network at the provider; a cached reading must remain available.
    await run(`stopPlayback();microsoftSpeech.speech=async()=>{throw new Error("测试网络不可用");};playLanguageReading();`);
    await wait('!microsoftSpeechJob && document.querySelector("#microsoft-status").textContent.includes("内置离线音色")');
    assert.equal(await run('toast.textContent.includes("测试网络不可用")'),true);
    await run(`window.originalTimeout=setTimeout;window.setTimeout=(fn,ms,...args)=>originalTimeout(fn,ms===85000?20:ms,...args);
      microsoftSpeech.speech=(text,voice,speed,signal)=>new Promise((resolve,reject)=>signal.addEventListener("abort",()=>reject(new DOMException("cancelled","AbortError")),{once:true}));playLanguageReading();`);
    await wait('!microsoftSpeechJob && document.querySelector("#microsoft-status").textContent.includes("超时")');
    assert.equal(await run('toast.textContent.includes("内置离线音色")'),true);
    await run('window.setTimeout=originalTimeout');
    await run(`microsoftSpeech.speech=(text,voice,speed,signal)=>new Promise((resolve,reject)=>signal.addEventListener("abort",()=>reject(new DOMException("cancelled","AbortError")),{once:true}));playLanguageReading();stopPlayback();`);
    await wait('!microsoftSpeechJob');
    // Android bridge contract: success, cancellation, failures; no actual handset is simulated here.
    await send("Page.addScriptToEvaluateOnNewDocument", {source:`
      window.YueNative={readProgress:()=>"{}",saveProgress:()=>true,stopAudio:()=>{},playAudio:id=>{window.offlineClip=id;},
        speakMicrosoft:(id,text,voice,speed)=>{window.nativeRequest={id,text,voice,speed};setTimeout(()=>{if(!window.holdNative)yueMicrosoftResult(id,!window.failNative,"测试服务失败",true);},100);},
        cancelMicrosoft:()=>{window.cancelledNative=true;},playReading:()=>true};
    `});
    await send("Page.navigate",{url:pathToFileURL(path.join(root,"assets/index.html")).href});
    await wait('!!document.querySelector("[data-action=lesson]")');
    await run(`showPage("language");progress.voice="msFemale";progress.speechEngine="microsoft";languageInput="你好，我哋一齊學廣東話。";render();processLanguage();playLanguageReading();`);
    await wait('!!window.nativeRequest && !microsoftSpeechJob');
    assert.equal(await run('nativeRequest.voice'),"msFemale");
    assert.equal(await run('document.querySelector("#microsoft-status").textContent.includes("缓存")'),true);
    await run('window.holdNative=true;playLanguageReading();stopPlayback()');
    await wait('!!window.cancelledNative');
    await b.screenshot("microsoft-android-interface");
    assert.deepEqual(b.errors,[]);
    writeFileSync(path.join(root,"build/microsoft-ui-verification.json"),JSON.stringify({desktop_real_cached_playback:true,
      bundled_audio_preferred:true,offline_failure_fallback:true,timeout_fallback:true,cancel_verified:true,android_bridge_contract:true,handset_tested:false},null,2));
    console.log("PASS: desktop real audio playback/download, course offline priority, network fallback, cancellation, Android bridge, mobile layout.");
  } finally { b.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
