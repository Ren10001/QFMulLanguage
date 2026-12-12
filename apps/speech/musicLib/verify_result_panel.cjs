"use strict";
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {mkdtempSync,writeFileSync} = require('node:fs');
const path = require('node:path');
const runtime = path.join(__dirname,'runtime');
const browser = spawn('C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',[
  '--headless','--no-first-run','--disable-background-networking','--disable-gpu','--mute-audio',
  '--autoplay-policy=no-user-gesture-required','--remote-debugging-pipe',
  '--user-data-dir='+mkdtempSync(path.join(runtime,'result-check-')),'about:blank'
],{stdio:['ignore','ignore','inherit','pipe','pipe'],windowsHide:true});
let buffer='',next=0,session;
const pending=new Map(),errors=[];
browser.stdio[4].setEncoding('utf8');
browser.stdio[4].on('data',chunk=>{
  buffer+=chunk;
  let index;
  while((index=buffer.indexOf('\0'))>=0){
    const message=JSON.parse(buffer.slice(0,index)); buffer=buffer.slice(index+1);
    if(message.method==='Runtime.exceptionThrown') errors.push(message.params.exceptionDetails);
    const task=pending.get(message.id);
    if(task){pending.delete(message.id);message.error?task.reject(new Error(JSON.stringify(message.error))):task.resolve(message.result);}
  }
});
browser.on('exit',code=>{for(const task of pending.values()) task.reject(new Error('Browser exited '+code));pending.clear();});
const send=(method,params={},bound=true)=>new Promise((resolve,reject)=>{
  const id=++next;pending.set(id,{resolve,reject});
  browser.stdio[3].write(JSON.stringify({id,method,params,sessionId:bound?session:undefined})+'\0');
});
async function run(expression){
  const result=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
  if(result.exceptionDetails) throw new Error(result.exceptionDetails.exception.description);
  return result.result.value;
}
async function wait(expression){
  for(let i=0;i<160;i++){
    if(await run(expression).catch(()=>false)) return;
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  throw new Error('Timed out: '+expression);
}
async function capture(name){
  const result=await send('Page.captureScreenshot');
  writeFileSync(path.join(runtime,name+'.png'),Buffer.from(result.data,'base64'));
}
async function enter(text){
  await run(`(()=>{const t=document.querySelector('#script textarea');t.value=${JSON.stringify(text)};t.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#generate-draft').click();})()`);
}
async function main(){
  const {targetInfos}=await send('Target.getTargets',{},false);
  session=(await send('Target.attachToTarget',{targetId:targetInfos.find(t=>t.type==='page').targetId,flatten:true},false)).sessionId;
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride',{width:1366,height:1000,deviceScaleFactor:1,mobile:false});
  await send('Page.navigate',{url:process.argv[2]||'http://127.0.0.1:7863/'});
  await wait('document.querySelector("#generate-draft") && document.querySelector("#result-player")');
  await run(`window.deepAudio=(root=document)=>[...root.querySelectorAll('audio'),...[...root.querySelectorAll('*')].filter(e=>e.shadowRoot).flatMap(e=>deepAudio(e.shadowRoot))]`);
  assert.equal(await run('document.querySelector("#editor-column").contains(document.querySelector("#result-card"))'),false);
  const sizes=await run(`(()=>{const r=s=>document.querySelector(s).getBoundingClientRect();return {result:r('#result-card').width,workspace:r('#workspace').width,player:r('#result-player').height};})()`);
  assert(sizes.result>=sizes.workspace*.95,JSON.stringify(sizes));
  assert(sizes.player>=240,JSON.stringify(sizes));
  await enter('界面布局测试');
  await wait('document.querySelector("#result-note").textContent.includes("正在本机生成语音")');
  assert(await run(`(()=>{let p=document.querySelector('#result-note p');while(p&&!p.matches('#result-card')){if(Number(getComputedStyle(p).opacity)<.95)return false;p=p.parentElement;}return true;})()`),'Running status must not fade while generating');
  await run('document.querySelector("#result-card").scrollIntoView({block:"start"})');
  assert(await run(`(()=>{const note=document.querySelector('#result-note').getBoundingClientRect(),player=document.querySelector('#result-player').getBoundingClientRect();return note.height>=54 && note.bottom<=player.top;})()`));
  await capture('result-generating');
  await wait('document.querySelector("#result-note").textContent.includes("本次语音已保存")');
  await capture('result-loaded');
  await wait('deepAudio(document.querySelector("#result-player")).some(a=>a.readyState>=1 && a.duration>0)');
  await wait('document.querySelector("#result-player #duration")?.textContent !== "0:00"');
  assert(await run(`(()=>{const e=document.querySelector('#result-details');return e.scrollWidth<=e.clientWidth+2;})()`),'Accordion must fit without horizontal scrolling');
  await run('document.querySelector("#result-player button[aria-label=播放]").click()');
  await wait('deepAudio(document.querySelector("#result-player")).some(a=>a.currentTime>0 && !a.paused)');
  await run('deepAudio(document.querySelector("#result-player")).forEach(a=>a.pause())');
  await capture('result-ready');
  await run(`document.querySelector('#result-details button').click()`);
  await wait('document.querySelector("#result-stats").getBoundingClientRect().height>=300');
  await capture('result-report');
  await run(`document.querySelector('#result-details button').click()`);
  await send('Emulation.setDeviceMetricsOverride',{width:320,height:900,deviceScaleFactor:1,mobile:true});
  await run('document.querySelector("#result-card").scrollIntoView({block:"start"})');
  await capture('result-mobile');
  assert.equal(await run('document.documentElement.scrollWidth>innerWidth'),false);
  await enter('界面错误状态测试');
  await wait('document.querySelector("#result-note").textContent.includes("本次生成未完成")');
  assert.deepEqual(errors,[]);
  console.log('PASS: full-width result, readable running state, existing WAV playback, expanded report, 320px layout, and error recovery.');
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>send('Browser.close',{},false).catch(()=>browser.kill()));
