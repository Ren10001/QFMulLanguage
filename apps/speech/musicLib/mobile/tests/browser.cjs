"use strict";
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {writeFileSync}=require('node:fs');
const launch=require('../../../cantonese-app/tests/browser-helper.cjs');
async function main(){
 const output=path.resolve(__dirname,'../build');
 const browser=await launch(output);const {send,run,wait}=browser;
 try{
  await send('Page.addScriptToEvaluateOnNewDocument',{source:`window.fixtureHistory=[];window.StudioNative={
   settings:()=>JSON.stringify({draft:'我哋一齊學廣東話。'}),saveDraft:t=>window.savedDraft=t,history:()=>JSON.stringify(fixtureHistory),
   connectComputer:(endpoint,token)=>{window.connectionArgs={endpoint,token};studioConnection({voices:[{id:'yue_test',name:'测试女声',status:'draft'}],ready:true});},
   generate:(id,data)=>{window.lastRequest=JSON.parse(data);studioEvent(id,{percent:12,stage:'连接在线服务',detail:'界面契约测试'});setTimeout(()=>studioEvent(id,{percent:85,stage:'正在导出 WAV'}),120);setTimeout(()=>{fixtureHistory=[{id:'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',text:lastRequest.text,title:'界面测试成品'}];studioEvent(id,{percent:100,stage:'合成完成',done:true});},250);},
   stop:()=>window.stopped=true,play:()=>window.played=true,exportWav:()=>window.exported=true,openHistory:id=>window.historyOpened=id};`});
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await send('Page.navigate',{url:pathToFileURL(path.resolve(__dirname,'../build/assets/index.html')).href});
  await wait('!!document.querySelector("#generate") && document.querySelector("#count").textContent.includes(String(document.querySelector("#text").value.length))');
  await run('document.querySelector("#preview").click()');
  assert.equal(await run('document.querySelectorAll("#reading ruby").length>3'),true);
  assert.equal(await run('document.documentElement.scrollWidth>innerWidth'),false);
  await run('document.querySelector("#generate").click()');
  await wait('document.querySelector("#percent").textContent==="100%"');
  assert.equal(await run('lastRequest.mode'),'online');
  await run('document.querySelector("#play").click();document.querySelector("#save").click()');
  assert.equal(await run('played&&exported'),true);
  await browser.screenshot('mobile-online-complete');
  await run('document.querySelector("[name=mode][value=local]").click()');
  assert.equal(await run('!document.querySelector("#connection-card").hidden'),true);
  await run('document.querySelector("#endpoint").value="http://192.168.1.10:8876";document.querySelector("#pairing").value="fixture-not-a-real-pairing-code";document.querySelector("#connect").click()');
  assert.equal(await run('document.querySelector("#local-voice").value'),'yue_test');
  await run('document.querySelector("#generate").click()');
  await wait('document.querySelector("#percent").textContent==="100%"');
  assert.equal(await run('lastRequest.mode'),'local');
  await run('document.querySelector("#generate").click();document.querySelector("#stop").click()');
  assert.equal(await run('stopped&&!document.querySelector("#generate").disabled'),true);
  assert.equal(await run('document.querySelector("#stage").textContent'),'已取消');
  assert.deepEqual(browser.errors,[]);
  writeFileSync(path.join(output,'ui-verification.json'),JSON.stringify({offline_jyutping:true,mobile_layout:true,online_bridge_contract:true,local_bridge_contract:true,progress_and_export_controls:true,handset_tested:false},null,2));
  console.log('PASS: mobile layout, offline Jyutping, mode choices, native bridge contract, progress, history and WAV export controls.');
 }finally{browser.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
