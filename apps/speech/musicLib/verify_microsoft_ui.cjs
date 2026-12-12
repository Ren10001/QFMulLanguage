"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const launch = require("../cantonese-app/tests/browser-helper.cjs");
async function main() {
  const b = await launch(path.join(__dirname,"runtime"));
  const {send,run,wait} = b;
  try {
    await send("Emulation.setDeviceMetricsOverride",{width:1366,height:1000,deviceScaleFactor:1,mobile:false});
    await send("Page.navigate",{url:process.argv[2] || "http://127.0.0.1:7860/"});
    await wait('!!document.querySelector("#script textarea")');
    await wait('document.readyState === "complete" && !!document.querySelector("#speech-provider input")');
    await new Promise(resolve=>setTimeout(resolve,1500));
    const click = async label => {
      await wait(`(()=>{for(const button of document.querySelectorAll('button')){
        if(button.textContent.trim()!==${JSON.stringify(label)} || !button.checkVisibility())continue;
        button.scrollIntoView({block:'center'});const rect=button.getBoundingClientRect();
        if(!button.contains(document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2)))continue;
        button.click();return true;
      }return false;})()`);
    };
    await run(`document.querySelector('#voice-actions button').click()`);
    await click("Microsoft 预设声音");
    await click("使用 Microsoft 音色");
    await wait('document.querySelector("#microsoft-voice").offsetParent!==null && document.querySelector("#generate").offsetParent!==null');
    assert.equal(await run('document.querySelector("#generate-draft").offsetParent===null'),true);
    await run(`(()=>{const text=document.querySelector('#script textarea');text.value='你好，我哋一齊學廣東話。';text.dispatchEvent(new Event('input',{bubbles:true}));})()`);
    await click("生成语音");
    await wait('document.querySelector("#result-note").textContent.includes("导出 WAV") || document.querySelector("#result-note").textContent.includes("Microsoft 语音已生成")',45000);
    assert.equal(await run('document.querySelector("#result-stats").textContent.includes("microsoft-online")'),true);
    assert.equal(await run('document.documentElement.scrollWidth>innerWidth'),false);
    await b.screenshot("microsoft-studio-desktop");
    await send("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
    assert.equal(await run('document.documentElement.scrollWidth>innerWidth'),false);
    await b.screenshot("microsoft-studio-mobile");
    assert.deepEqual(b.errors,[]);
    console.log("PASS: Microsoft preset selection, draft-independent generate button, actual cached WAV, report, mobile layout.");
  } catch(error) {
    console.log(await run('document.body.innerText.slice(0,8000)'));
    await b.screenshot("microsoft-studio-error");
    throw error;
  } finally { b.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
